"""Measure a running landing canvas and a representative real form contrast pair."""
import json
from pathlib import Path
import re
from statistics import median
from playwright.sync_api import sync_playwright


def luminance(color):
    values=[int(value)/255 for value in re.findall('[0-9]+',color)[:3]]
    values=[value/12.92 if value<=.04045 else ((value+.055)/1.055)**2.4 for value in values]
    return .2126*values[0]+.7152*values[1]+.0722*values[2]


def main():
    base='http://127.0.0.1:8021'
    with sync_playwright() as play:
        browser=play.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',args=['--enable-unsafe-swiftshader'])
        page=browser.new_page(viewport={'width':1440,'height':1000},reduced_motion='no-preference')
        page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') else r.abort())
        page.goto(base);page.locator('canvas').first.wait_for(timeout=15000)
        intervals=page.evaluate("""() => new Promise(resolve=>{let stamps=[];function tick(t){stamps.push(t);if(stamps.length<61)requestAnimationFrame(tick);else resolve(stamps.slice(1).map((v,i)=>v-stamps[i]));}requestAnimationFrame(tick);})""")
        report={'canvasCount':page.locator('canvas').count(),'rafSamples':len(intervals),'medianFrameIntervalMs':median(intervals),'p95FrameIntervalMs':sorted(intervals)[56]}
        page.goto(base+'/workspace/smart-engine?view=model-lab');panel=page.get_by_test_id('ave-lab');panel.locator('summary').click()
        field=panel.get_by_label('Question',exact=True)
        colors=field.evaluate('(node)=>({foreground:getComputedStyle(node).color,background:getComputedStyle(node).backgroundColor})')
        a,b=luminance(colors['foreground']),luminance(colors['background']);report['contrast']={**colors,'ratio':(max(a,b)+.05)/(min(a,b)+.05)}
        field.focus();report['focus']=field.evaluate('(node)=>({active:node===document.activeElement,focusVisible:node.matches(":focus-visible"),outline:getComputedStyle(node).outlineStyle})')
        browser.close()
    Path('../../part-21/vyn-accessibility.json').write_text(json.dumps(report,indent=2));print(report)


if __name__=='__main__':main()
