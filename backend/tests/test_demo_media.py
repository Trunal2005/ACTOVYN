from fastapi.testclient import TestClient

from app.main import app


def test_demo_media_has_explicit_paths_and_seekable_ranges(tmp_path, monkeypatch):
    monkeypatch.setenv('ACTOVYN_DEMO_MEDIA_DIR', str(tmp_path/'media'))
    monkeypatch.setenv('ACTOVYN_KNOWLEDGE_DIR', str(tmp_path/'knowledge'))
    media = tmp_path/'media'
    media.mkdir()
    (media/'unrelated.mp4').write_bytes(b'private')
    (media/'ACTOVYN-full-walkthrough.mp4').write_bytes(b'0123456789')
    with TestClient(app, base_url='http://127.0.0.1') as client:
        assert client.get('/demo-media/status').json()=={'full':True,'short':False}
        assert client.get('/demo-media/short.mp4').status_code==404
        assert client.get('/demo-media/unrelated.mp4').status_code==422
        reply=client.get('/demo-media/full.mp4',headers={'Range':'bytes=3-5'})
        assert reply.status_code==206
        assert reply.content==b'345'
        assert reply.headers['content-type']=='video/mp4'
