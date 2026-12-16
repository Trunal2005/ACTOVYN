"""Record OCR landmark recall on actual ACTOVYN UI captures, separate from fixtures."""
from io import BytesIO

from measure_07b import OUT, Image, json, recognize, sha256

CAPTURES = {
    '01-screenshot-guidance.png': ('ScreenCoach','Frame preview','Recognized text','Connection timeout'),
    '06-engine-desktop.png': ('Smart AI Engine','Runtime readiness','Dedicated Ollama','Workflow capability'),
    '07-agent-scope.png': ('Action Agent','Instruction','Plan and preview','Recent runs'),
}


def main():
    records=[]
    for name,expected in CAPTURES.items():
        data=(OUT/'screenshots'/name).read_bytes()
        with BytesIO() as converted, Image.open(BytesIO(data)) as image:
            image.thumbnail((2200,2400))
            image.save(converted,format='PNG')
            frame=recognize(converted.getvalue(),'eng')
        visible=' '.join(item.text for item in frame.regions).casefold()
        records.append({'file':name,'sha256':sha256(data).hexdigest(),'expected':list(expected),
                        'detected':[label for label in expected if label.casefold() in visible],
                        'elapsed_ms':frame.elapsed_ms,'text':[item.text for item in frame.regions]})
    (OUT/'ocr-application-landmarks.json').write_text(json.dumps(records,indent=2,ensure_ascii=False),encoding='utf-8')
    for entry in records:
        print(entry['file'],len(entry['detected']),len(entry['expected']))


if __name__=='__main__':
    main()
