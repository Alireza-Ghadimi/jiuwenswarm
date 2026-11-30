"""Use the signed-in Gmail connector through the local Codex app server, without a model turn."""
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parent
RECIPIENT='arghadimi.bme@gmail.com'


class Gmail:
    def __enter__(self):
        cli=Path.home()/'.local/bin/codex'
        self.proc=subprocess.Popen([str(cli),'app-server','--listen','stdio://'],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
        self.seq=0
        self.request('initialize',{'clientInfo':{'name':'longmemeval-status','version':'1.0'},'capabilities':{'experimentalApi':True}})
        self.write({'method':'initialized'})
        result=self.request('thread/start',{'cwd':str(ROOT),'ephemeral':True,'approvalPolicy':'never','sandbox':'read-only'})
        self.thread=result['thread']['id']
        return self

    def write(self,packet):
        self.proc.stdin.write(json.dumps(packet)+'\n')
        self.proc.stdin.flush()

    def request(self,method,params):
        self.seq+=1
        self.write({'id':self.seq,'method':method,'params':params})
        for line in self.proc.stdout:
            p=json.loads(line)
            if 'method' in p:
                if 'id' in p:
                    self.write({'id':p['id'],'error':{'code':-32601,'message':'Unsupported interaction'}})
                continue
            if p.get('id')!=self.seq:continue
            if 'error' in p:raise RuntimeError(str(p['error'])[:450])
            return p['result']
        raise RuntimeError('Connector session ended.')

    def call(self,tool,args):
        result=self.request('mcpServer/tool/call',dict(threadId=self.thread,server='codex_apps',tool=tool,arguments=args))
        if result.get('isError'):raise RuntimeError(str(result.get('content'))[:450])
        return result

    def __exit__(self,*exc):
        self.proc.stdin.close()
        try:self.proc.wait(timeout=4)
        except subprocess.TimeoutExpired:self.proc.terminate();self.proc.wait(timeout=8)

if __name__=='__main__':
    with Gmail() as g:
        p=g.call('gmail.get_profile',{})
        print(str(p)[:550],flush=True)
