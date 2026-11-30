from pathlib import Path
from functools import lru_cache
import sys
import yaml
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'agent-memory'
sys.path.insert(0, str(SOURCE))
sys.path.insert(0, str(ROOT / "deps"))
from jiuwen_memory.api import assemble
from jiuwen_memory.common.embedder.base import Embedder, EmbedderProducer
from jiuwen_memory.common.base import PluginType
from jiuwen_memory.common.type_def import Context, Scope
from datetime import datetime, timezone
from jiuwen_memory.api import Surface
from jiuwen_memory.common.security import new_request_context
from jiuwen_memory.common.security.types import AuthContext, Role

def _dev_security(scope):
    actor = AuthContext(actor=scope, role=Role.USER, credential_type='internal', auth_method='internal', authenticated_at=datetime.now(timezone.utc))
    return new_request_context(actor,surface=Surface.INTERNAL)

class LocalBGE(Embedder):
    def __init__(self):
        model = Path.home()/'.cache/mem-jiuwen/hindsight-bge'
        self.tokenizer = Tokenizer.from_file(str(model/'tokenizer.json'))
        self.tokenizer.enable_padding()
        self.tokenizer.enable_truncation(max_length=512)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 3
        self.model = ort.InferenceSession(str(model/'model.onnx'), options, providers=['CPUExecutionProvider'])

    def dimension(self): return 384
    def plugin_type(self): return PluginType.EMBEDDER
    def health(self): pass
    def embed(self, texts):
        result = []
        for i in range(0, len(texts), 16):
            tokens = self.tokenizer.encode_batch(texts[i:i+16])
            inputs = {name: np.asarray([getattr(t, attr) for t in tokens], dtype=np.int64)
                      for name, attr in [('input_ids','ids'),('attention_mask','attention_mask'),('token_type_ids','type_ids')]}
            vec = self.model.run(None, inputs)[0][:,0,:]
            result.extend((vec / np.linalg.norm(vec,axis=1,keepdims=True)).tolist())
        return result

@EmbedderProducer.register('local_bge_small')
def build_bge(config):
    return embedder()

embedder = lru_cache(maxsize=1)(LocalBGE)

def open_memory(directory, case):
    cfg = yaml.safe_load((SOURCE/'deploy/local/document-memory-http.yaml').read_text())['memory_api']
    cfg['globals'].update(llm_base_url='http://127.0.0.1:30000/v1', llm_api_key='local', llm_model='MemTensor/MemT-1.0-Nano',
                          llm_timeout=660,embedder_dim=384,watch_document=False)
    cfg['embedder']['default'] = 'local_bge_small'
    cfg['markdown_store']['default']['params']['root'] = str(directory.resolve())
    cfg['extractor']['default']['params']['extractor_language'] = 'en'
    api = assemble(config=cfg)
    scope = Scope(org='longmemeval',user=case)
    return api, scope, _dev_security(scope)
