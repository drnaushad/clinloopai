"""Owned client-process deadline; never signal the model server or claim cancellation."""
import subprocess,time

def execute(command,*,timeout,stdout_path,stderr_path):
    started=time.monotonic()
    with stdout_path.open('wb') as out,stderr_path.open('wb') as err:
        process=subprocess.Popen(command,stdout=out,stderr=err)
        try:
            code=process.wait(timeout=timeout)
            return dict(exit=code,timed_out=False,wall_seconds=time.monotonic()-started)
        except subprocess.TimeoutExpired:
            process.kill();process.wait()
            return dict(exit=process.returncode,timed_out=True,wall_seconds=time.monotonic()-started,server_execution_unknown=True,stop_all_remaining_requests=True)
