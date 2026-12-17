"""Exercise real local playback, caption cues, seeking and narrow layout."""
import argparse
import json
from pathlib import Path

from playwright.sync_api import expect,sync_playwright


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',default='http://127.0.0.1:8000')
    parser.add_argument('--browser',required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--unavailable',action='store_true')
    args=parser.parse_args()
    with sync_playwright() as automation:
        browser=automation.chromium.launch(executable_path=args.browser)
        page=browser.new_page(viewport={'width':1440,'height':900})
        external=[]
        def local_only(route):
            if route.request.url.startswith(args.base+'/'):
                route.continue_()
            else:
                external.append(route.request.url)
                route.abort()
        page.route('**/*',local_only)
        errors=[]
        page.on('pageerror',lambda error:errors.append(str(error)))
        media_requests=[]
        page.on('request',lambda request:media_requests.append(request.url) if request.url.endswith('.mp4') else None)
        page.goto(args.base)
        expect(page.get_by_role('link',name='Watch demo')).to_be_visible()
        assert not media_requests
        page.get_by_role('link',name='Watch demo').click()
        expect(page.get_by_role('heading',name='Watch ACTOVYN in action')).to_be_visible()
        if args.unavailable:
            expect(page.get_by_text('Local video unavailable',exact=True)).to_be_visible()
            assert not media_requests
            assert not external and not errors
            args.out.parent.mkdir(parents=True,exist_ok=True)
            args.out.write_text(json.dumps({'missingMediaFallback':True,'externalRequests':external},indent=2))
            browser.close()
            return
        video=page.locator('video')
        expect(video).to_be_visible()
        assert video.evaluate('video => video.paused && video.preload === "none"')
        page.get_by_role('button',name='Documents and citations',exact=False).click()
        page.wait_for_function('document.querySelector("video").currentTime > 45')
        video.evaluate('video => video.muted=true')
        video.evaluate('video => video.play()')
        page.wait_for_function('!document.querySelector("video").paused')
        video.evaluate('video => video.pause()')
        assert video.evaluate('video => video.paused')
        chapter = page.get_by_role('button', name='Documents and citations', exact=False)
        expect(chapter).to_have_attribute('aria-current', 'location')
        page.get_by_role('button', name='Complete walkthrough', exact=False).click()
        expect(chapter).to_have_attribute('aria-current', 'location')
        page.get_by_role('button',name='English captions').click()
        assert video.evaluate('video => video.textTracks[0].mode==="disabled"')
        page.get_by_role('button',name='English captions').click()
        page.wait_for_function('document.querySelector("video").textTracks[0].cues?.length>5')
        page.get_by_role('button',name='Product showcase',exact=False).click()
        expect(video).to_have_attribute('src','/demo-media/short.mp4')
        video.evaluate('video => {video.muted=true; return video.play()}')
        page.wait_for_function('document.querySelector("video").currentTime>0.2')
        video.evaluate('video => video.requestFullscreen()')
        assert video.evaluate('video => document.fullscreenElement===video')
        page.evaluate('document.exitFullscreen()')
        page.set_viewport_size({'width':390,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        assert not errors,errors
        assert not external,external
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(json.dumps({'landingDoesNotFetchVideo':True,'seek':True,'playPause':True,
                                        'englishCaptionsLoaded':True,'bothCuts':True,'fullscreen':True,
                                        'mobileWidth':390,'externalRequests':external},indent=2))
        browser.close()


if __name__=='__main__':
    main()
