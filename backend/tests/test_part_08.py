"""Part 08 intent features, provider telemetry, and geometry preservation."""
from io import BytesIO

from PIL import Image, ImageDraw

from app.inference import provider_metrics
from app.intent_routing import route_instruction
from app.ocr import image_pixels
from test_knowledge import client


def test_batch_routing_preserves_plural_language_and_policy():
    assert route_instruction('Approved meeting actions ke local issue drafts alag chahiye.').workflow=='meeting.batch_issue_drafts'
    assert route_instruction('Write a source-backed brief on the maintenance documentation.').workflow=='documents.evidence_brief'
    assert route_instruction('Draft a local issue, then publish the draft to GitHub.').outcome=='unsupported'


def test_provider_metrics_use_nanoseconds_and_preserve_unknowns():
    result=provider_metrics({'total_duration':3_000_000_000,'prompt_eval_duration':500_000_000,
                             'eval_duration':2_000_000_000,'eval_count':60,'load_duration':True})
    assert result.total_ms==3000 and result.prompt_ms==500 and result.generation_ms==2000
    assert result.tokens_per_second==30 and result.output_tokens==60
    assert result.load_ms is None and result.prompt_tokens is None
    assert provider_metrics({'eval_count':9,'eval_duration':0}).tokens_per_second is None


def test_low_contrast_profile_keeps_original_coordinates_and_blank_image():
    canvas=Image.new('L',(400,200),190)
    buffer=BytesIO()
    canvas.save(buffer,format='PNG')
    processed,width,height=image_pixels(buffer.getvalue(),'low-contrast')
    with Image.open(BytesIO(processed)) as blank:
        assert (width,height)==blank.size==(400,200)
        assert len(blank.getcolors())==1
    ImageDraw.Draw(canvas).rectangle((120,60,250,110),fill=155)
    buffer=BytesIO()
    canvas.save(buffer,format='PNG')
    processed,width,height=image_pixels(buffer.getvalue(),'low-contrast')
    with Image.open(BytesIO(processed)) as profile:
        assert profile.size==(width,height)==(400,200)
        assert profile.getpixel((160,85))==0
        assert profile.getpixel((50,40))==255


def test_snapshot_comparison_is_bounded_by_repository_and_known_paths(client):
    api='/api/v1/repositories'
    first=client.post(api,json={'name':'Synthetic comparison','files':{'reader.py':'value = 1\n','unused.py':'pass\n'}})
    assert first.status_code==201
    root=first.json()
    second=client.post(api,params={'repo':root['id']},json={
        'name':'Synthetic comparison','files':{'reader.py':'value = 2\n','added.py':'enabled = True\n'}})
    assert second.status_code==201
    endpoint=f'{api}/{root["id"]}/{second.json()["snapshot"]}/compare'
    query={'base':root['snapshot']}
    report=client.get(endpoint,params=query)
    assert report.status_code==200
    assert [row['status'] for row in report.json()['changes']]==['added','modified','removed']
    patch=client.get(endpoint,params=query | {'path':'reader.py'}).json()['patch']
    assert '-value = 1' in patch and '+value = 2' in patch
    assert client.get(endpoint,params=query | {'path':'../reader.py'}).status_code==404
    other=client.post(api,json={'name':'Other synthetic repo','files':{'reader.py':'value = 3\n'}}).json()
    assert client.get(endpoint,params={'base':other['snapshot']}).status_code==404
