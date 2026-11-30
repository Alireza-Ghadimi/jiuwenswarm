"""Run a single GB10 MemT process with a guard on system-wide unified memory."""
import json
import os
from pathlib import Path
import signal
import subprocess
import time

out = Path(__file__).resolve().parent
runtime = Path.home()/'.cache/mem-jiuwen'
repo = Path.home()/'Mem-Jiuwen'
def available():
    with open('/proc/meminfo') as stream:
        return next(int(line.split()[1])/1048576 for line in stream if line.startswith('MemAvailable:'))

def main():
    width=int(os.environ.get('MEMT_SMOKE_CAP','16'))
    env=dict(os.environ,CUDA_VISIBLE_DEVICES='0',PATH=f"{runtime}/memt-venv/bin:{runtime}/bootstrap/bin:"+os.environ['PATH'],
             CPATH=f'{runtime}/python-headers/usr/include/python3.12:{runtime}/python-headers/usr/include')
    args=[str(runtime/'memt-venv/bin/python'),'-m','memt_sglang.launch','--model-path',str(runtime/'checkpoint'),
          '--port','30000','--served-model-name','MemTensor/MemT-1.0-Nano','--state-directory',str(runtime/'state'),
          '--tp-size','1','--ep','1','--dp-size','1','--dtype','bfloat16','--context-length','32768',
          '--max-prefill-tokens','30720','--max-total-tokens','32768','--min-kv-tokens','2048',
          '--max-running-requests',str(width),'--max-sessions-per-rank',str(width+2),
          '--max-inflight-commits-per-rank',str(width),'--mem-fraction-static','0.78','--attention-backend','triton',
          '--linear-attn-backend','triton','--mamba-ssm-dtype','float32','--moe-runner-backend','triton',
          '--sampling-backend','pytorch','--tool-call-parser','qwen3_coder','--reasoning-parser','qwen3',
          '--default-chat-template-kwargs','{"enable_thinking":false}','--disable-custom-all-reduce']
    minimum=available()
    if minimum<24: raise RuntimeError('Insufficient startup memory reserve')
    proc=subprocess.Popen(args,cwd=repo,env=env,start_new_session=True)
    last=0
    try:
        while proc.poll() is None:
            free=available()
            minimum=min(minimum,free)
            if free<23 or time.monotonic()-last>=5:
                f=out/'guard.tmp'
                f.write_text(json.dumps(dict(available_gib=free,minimum_gib=minimum,trip_gib=23,required_gib=20,
                            sampled_unix=time.time(),cap=width))+'\n')
                f.replace(out/'guard.json')
                last=time.monotonic()
            if free<23:
                os.killpg(proc.pid,signal.SIGKILL)
                raise RuntimeError(f'Unified memory guard tripped at {free:.2f} GiB')
            time.sleep(.15)
        return proc.returncode
    finally:
        if proc.poll() is None: os.killpg(proc.pid,signal.SIGTERM)
if __name__=='__main__':
    raise SystemExit(main())
