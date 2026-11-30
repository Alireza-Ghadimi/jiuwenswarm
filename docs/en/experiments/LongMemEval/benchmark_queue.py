"""Run the two independent writers and release the full run after its first 24 verified cases."""
import json
import os
import socket
import subprocess
import time
import traceback
import urllib.request
from pathlib import Path
from job_state import BASE, FIRST, FULL, REPORTS, SMOKE, cases, check_pair, dashboard, folder, load, read_optional, save, utc

RUNTIME = Path.home()/'.cache/mem-jiuwen'
REPO = Path.home()/'Mem-Jiuwen'
NATIVE = str(RUNTIME/'memt-venv/bin/python')
SWARM = str(RUNTIME/'swarm-venv/bin/python')
STATE = BASE/'worker-status.json'


def command(args, **kwargs):
    return subprocess.run([str(a) for a in args], text=True, check=True, **kwargs)


def active(unit):
    result=subprocess.run(['systemctl','--user','show','--property=ActiveState','--value',unit],
                          capture_output=True,text=True)
    return result.stdout.strip() in ('active','activating','reloading','deactivating')


def occupied(port):
    try:
        with socket.create_connection(('127.0.0.1',port),timeout=2):
            return True
    except OSError:
        return False


def launch(unit, cwd, args, *, env=None, options=()):
    command(['systemd-run','--user','--collect','--service-type=exec','--unit='+unit,'--working-directory='+str(cwd),
             *['--setenv='+k+'='+str(v) for k,v in (env or {}).items()], *options,'--expand-environment=no','--',*args])


class Queue:
    def __init__(self):
        self.catalog=cases()
        self.attempts=read_optional(STATE).get('attempts',{})
        self.issues=[]

    def ensure(self, unit, cwd, args, *, env=None, options=(), backoff=300):
        if active(unit):
            return
        now=time.time()
        previous=self.attempts.get(unit,0)
        if previous:
            self.issues.append(f'{unit} exited before its expected receipt. Checking again after the retry interval.')
        if now-previous>=backoff:
            self.attempts[unit]=now
            try:
                launch(unit,cwd,args,env=env,options=options)
            except (OSError,subprocess.CalledProcessError) as exc:
                self.issues.append(f'{unit} could not start ({exc}).')

    def servers(self):
        if not occupied(30000) and not active('memt-gb10'):
            self.ensure('memt-gb10',REPO,[REPO/'memt-1.0/inference/start_memt_nano_gb10.sh',RUNTIME/'checkpoint'],
                        env={'MEMT_RUNTIME_DIR':RUNTIME,'MEMT_PYTHON':NATIVE,
                             'PATH':str(RUNTIME/'bootstrap/bin')+':'+os.environ['PATH']},
                        options=['--property=StandardOutput=append:'+str(RUNTIME/'memt-gb10.log'),'--property=StandardError=inherit'])
        if not occupied(8890) and not active('hindsight-gb10'):
            self.ensure('lme-small-hindsight-start',REPO,[REPO/'start-hindsight-gb10.sh'])
        healthy=[]
        for port in (30000,8890):
            try:
                with urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=7) as response:
                    ok=response.status==200
            except OSError:
                ok=False
            if not ok:self.issues.append(f'Service on port {port} is starting or is unavailable.')
            healthy.append(ok)
        return healthy

    def mail(self, kind):
        if not (REPORTS/(kind+'.json')).exists():
            self.ensure('lme-small-mail-'+kind,BASE,['/usr/bin/python3',BASE/'mail_status.py',kind])

    def restore_bank_settings(self, checkpoint):
        # The owner deliberately starts this disabled service when ready to resume.
        from ingest import API, api
        for bank_id, bank in checkpoint['banks'].items():
            previous=bank['auto_consolidation_before_pause']
            value=previous['effective'] if previous['overridden'] else None
            request=urllib.request.Request(API+'/'+bank_id+'/config', method='PATCH',
                headers={'Content-Type':'application/json'},
                data=json.dumps({'updates':{'enable_auto_consolidation':value}}).encode())
            with urllib.request.urlopen(request,timeout=30):
                pass
            current=api({'handle':bank_id},'/config')
            if current['overrides'].get('enable_auto_consolidation') != value:
                raise RuntimeError(f'Could not restore consolidation policy for {bank_id}')
        save(BASE/'pause-checkpoint.json',{**checkpoint,'resumed_at':utc().isoformat()})

    def run_tick(self):
        self.issues=[]
        if (BASE/'FINAL.json').exists():
            self.mail('final')
            if (REPORTS/'final.json').exists():
                command(['systemctl','--user','disable','--now','lme-small-email.timer'])
                return True
            return False
        native, hindsight=self.servers()
        checkpoint=read_optional(BASE/'pause-checkpoint.json')
        if checkpoint and not checkpoint.get('resumed_at'):
            if not hindsight:return False
            self.restore_bank_settings(checkpoint)
        source=self.catalog[:24]
        if not (SMOKE/'hindsight.json').exists() and hindsight:
            self.ensure('lme-selected24-smoke-hindsight',FIRST,[SWARM,'-u','smoke.py','hindsight'])
        if (SMOKE/'memt.json').exists() and (SMOKE/'hindsight.json').exists():
            self.mail('smoke')
        if not (BASE/'phase-2.json').exists():
            if native and (not (SMOKE/'memt.json').exists() or not all((folder(r)/'memt.json').exists() for r in source)):
                self.ensure('lme-small-tensors',FIRST,[FIRST/'tensor-worker.sh'])
            if hindsight and not all((folder(r)/'hindsight.json').exists() for r in source):
                self.ensure('lme-selected24-hindsight',FIRST,[SWARM,'-u','ingest.py','hindsight'])
            if not active('lme-selected24-status') and hindsight and not all((folder(r)/'hindsight.json').exists() for r in source):
                self.ensure('lme-selected24-status',FIRST,['/usr/bin/python3','-u','status.py','--watch'])
            if all((folder(r)/'memt.json').exists() and (folder(r)/'hindsight.json').exists() for r in source):
                for row in source:check_pair(folder(row), row)
                save(BASE/'phase-2.json',dict(at=utc().isoformat(),verified_cases=[r['id'] for r in source]))
        if (BASE/'phase-2.json').exists():
            remaining=self.catalog[24:]
            if native and not all((folder(r)/'memt.json').exists() for r in remaining):
                self.ensure('lme-full-tensors',FULL,[NATIVE,'-u',FIRST/'ingest.py','memt'],env={'LME_ARCHIVE':FULL})
            next_bank=next((r for r in remaining if not (folder(r)/'hindsight.json').exists()),None)
            if hindsight and next_bank:
                self.ensure('lme-full-hindsight-'+next_bank['id'].replace('_','-'),FULL,[SWARM,'-u',FIRST/'ingest.py','hindsight'],
                            env={'LME_ARCHIVE':FULL,'LME_CASE':next_bank['id']})
            routing_done = read_optional(BASE/'full-chat-tensors/complete.json').get('verified') == 23867
            if routing_done and not next_bank and all((folder(r)/'memt.json').exists() for r in remaining):
                for row in self.catalog:check_pair(folder(row), row)
                save(BASE/'FINAL.json',dict(at=utc().isoformat(),cases=500,verified_sessions=sum(r['sessions'] for r in self.catalog),verified_chat_tensors=23867))
        marker=BASE/'native-session.json'
        if marker.exists() and time.time()-marker.stat().st_mtime>360:
            self.issues.append('MemT is working on or recovering its previous benchmark session. Its worker log records lease waits.')
        return False

    def run(self):
        while True:
            try:
                if self.run_tick():return
            except Exception as exc:
                self.issues.append(f'Queue check failed: {exc}')
                traceback.print_exc()
            save(STATE,dict(at=utc().isoformat(),issues=self.issues,attempts=self.attempts))
            try:dashboard()
            except Exception:traceback.print_exc()
            time.sleep(60)


if __name__=='__main__':
    Queue().run()
