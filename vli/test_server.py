"""Offline HTTP contract tests; no model or agent calls."""
import importlib.util, os, pathlib, tempfile, threading, unittest, urllib.request, urllib.error, json
class Contract(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.old=os.environ.get("HOME")
        os.environ["HOME"]=self.tmp.name
        spec=importlib.util.spec_from_file_location("vli",pathlib.Path(__file__).with_name("server.py"))
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
        self.server=self.m.ThreadingHTTPServer(("127.0.0.1",0),self.m.Handler)
        threading.Thread(target=self.server.serve_forever,daemon=True).start()
    def tearDown(self):
        self.server.shutdown();self.server.server_close()
        if self.old is None:os.environ.pop("HOME",None)
        else:os.environ["HOME"]=self.old
        self.tmp.cleanup()
    def request(self,path,token=None,body=None):
        h={} if token is None else {"Authorization":"Bearer "+token}
        req=urllib.request.Request("http://127.0.0.1:"+str(self.server.server_port)+path,headers=h,data=None if body is None else json.dumps(body).encode())
        try:
            with urllib.request.urlopen(req,timeout=5) as r:return r.status,r.read()
        except urllib.error.HTTPError as e:return e.code,e.read()
    def test_ui(self):
        status,body=self.request("/")
        self.assertEqual(status,200);self.assertIn(b"DOLLAZ.OS",body)
    def test_auth(self):
        self.assertEqual(self.request("/api/state")[0],401)
    def test_state(self):
        status,body=self.request("/api/state",self.m.TOKEN)
        self.assertEqual(status,200);self.assertEqual(json.loads(body)["jobs"],[])
    def test_health(self):
        self.assertEqual(self.request("/api/health",self.m.TOKEN)[0],200)
    def test_invalid_prompt(self):
        self.assertEqual(self.request("/api/chat",self.m.TOKEN,{"prompt":""})[0],400)
if __name__=="__main__":unittest.main()
