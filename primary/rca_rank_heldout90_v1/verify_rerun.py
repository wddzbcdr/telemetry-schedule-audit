"""Execute all 90 conditions per case independently again; compare JSON byte-for-byte."""
import campaign as c
from concurrent.futures import ProcessPoolExecutor, as_completed
import json,hashlib
if __name__=='__main__':
    hashes={}
    with ProcessPoolExecutor(max_workers=5) as ex:
        fs={ex.submit(c.run_case,p):p for p in c.PLAN}
        for future in as_completed(fs):
            p=fs[future]; name=p['case']; data=future.result()
            fresh=(json.dumps(data,indent=1,sort_keys=True,allow_nan=False)+'\n').encode()
            original=(c.CHECK/(name+'.json')).read_bytes()
            assert fresh==original,name
            hashes[name]=hashlib.sha256(fresh).hexdigest()
            print('PASS', name, hashes[name],flush=True)
    assert len(hashes)==90
    print('PASS all 90 checkpoint JSON (2520 conditions) byte-identical',flush=True)
