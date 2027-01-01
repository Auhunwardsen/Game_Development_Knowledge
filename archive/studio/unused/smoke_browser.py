from playwright.sync_api import sync_playwright
from pathlib import Path
import json, wave, io, sys, os
ROOT=Path(__file__).resolve().parents[2]
from PIL import Image
buf=io.BytesIO(); Image.new('RGBA',(32,24),(255,0,20,128)).save(buf,format='PNG')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN') or None,args=['--no-sandbox'])
 page=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(Path(sys.argv[1]).resolve().as_uri())
 page.locator('#exSources').wait_for();assert page.locator('#exSources').inner_text()==str(len(json.loads((ROOT/'tools/studio_ui/catalog.json').read_text())))

 page.keyboard.press('Control+k')
 assert page.locator('#studioQuickDialog').is_visible()
 page.locator('#studioQuickSearch').fill('skeletal')
 page.keyboard.press('Enter')
 assert page.locator('#room-motion').is_visible()
 assert page.locator('#studioCurrentRoom').inner_text()=='Motion Capture'
 page.locator('#studioNavToggle').click()
 assert not page.locator('#studioNavigation').is_visible()
 page.locator('#studioNavToggle').click()
 assert page.locator('#studioNavigation').is_visible()
 page.locator('#studioDensity').click()
 assert page.locator('body').evaluate("e=>e.classList.contains('studio-compact')")
 page.locator('#studioDensity').click()
 page.locator('#tab-narrative').click()
 page.locator('#narSample').click()
 page.locator('#narAudit').click()
 assert 'PASS' in page.locator('#narAuditResults').inner_text()
 page.locator('#narPlay').click()
 page.get_by_role('button',name='Ask for the archive key',exact=True).click()
 page.get_by_role('button',name='Copy the town records',exact=True).click()
 assert 'ENDING' in page.locator('#narPlayState').inner_text()
 with page.expect_download() as d:page.locator('#narExport').click()
 assert json.loads(Path(d.value.path()).read_text())['schema']=='gdk-narrative/1'
 page.locator('#narSave').click()
 assert 'Saved locally' in page.locator('#narStatus').inner_text()
 for w in (360,760,1440):
  page.set_viewport_size({'width':w,'height':900})
  assert page.locator('body').evaluate('e=>e.scrollWidth<=window.innerWidth+1'), f'narrative overflow at {w}px'
 page.set_viewport_size({'width':1440,'height':1000})
 page.locator('#studioOverview').click()
 assert page.locator('#studioOverviewDialog').is_visible()
 assert page.locator('#studioOverviewRooms .overview-room').count()==17
 page.locator('#studioOverviewClose').click()
 page.locator('#studioLayout').click()
 assert not page.locator('body').evaluate("e=>e.classList.contains('studio-wide')")
 page.locator('#studioLayout').click()
 assert page.locator('body').evaluate("e=>e.classList.contains('studio-wide')")
 page.locator('#tab-anim').click()
 assert page.locator('#animOrbitCanvas').is_visible()
 page.locator('#animViewPlanar').click()
 assert page.locator('#animCanvas').is_visible()
 page.locator('#animViewOrbit').click()
 assert page.locator('#animOrbitCanvas').is_visible()
 page.locator('#animFocus').click()
 assert not page.locator('.anim-inspector').is_visible()
 page.locator('#animFocus').click()
 assert page.locator('.anim-inspector').is_visible()
 if page.evaluate('STUDIO.clips.length'):
  page.locator('#animTimelineEnd').click()
  assert page.evaluate('animFrame===STUDIO.clips[curClipIdx].frames.length-1')
 for w in (360,760,1440):
  page.set_viewport_size({'width':w,'height':900})
  assert page.locator('body').evaluate('e=>e.scrollWidth<=window.innerWidth+1'), f'animation overflow at {w}px'
 page.set_viewport_size({'width':1440,'height':1000})
 page.locator('#tab-model').click()
 assert page.locator('#modelCanvas').is_visible()
 page.locator('#modelZoomIn').click()
 assert page.evaluate('GDKViewUI.state().camera.zoom')>1
 page.locator('#viewMaterial').click()
 assert page.evaluate('GDKViewUI.state().camera.zoom')>1
 page.locator('#viewGeometry').click()
 page.locator('#modelFit').click()
 assert page.evaluate('GDKViewUI.state().camera.zoom')==1
 for w in (360,760,1440):
  page.set_viewport_size({'width':w,'height':900})
  page.wait_for_timeout(100)
  assert page.locator('body').evaluate('e=>e.scrollWidth<=window.innerWidth+1'), f'model overflow at {w}px'
 page.locator('#tab-exchange').click()
 for w in (360,760,1024,1440,1920):
  page.set_viewport_size({'width':w,'height':900})
  assert page.locator('body').evaluate('e=>e.scrollWidth<=window.innerWidth+1'), f'horizontal overflow at {w}px'
 page.set_viewport_size({'width':1440,'height':1000})
 page.locator('#exSearch').fill('wooden chair');assert page.locator('.source-card').count()==2
 page.locator('#exSearch').fill('')
 payload=buf.getvalue();page.locator('#exFile').set_input_files([{'name':'sample.png','mimeType':'image/png','buffer':payload},{'name':'bad.exe','mimeType':'application/octet-stream','buffer':b'no'}])
 assert page.locator('#exCount').inner_text()=='1';assert '1 rejected' in page.locator('#exStatus').inner_text()
 with page.expect_download() as d:page.locator('#exOriginal').click()
 assert Path(d.value.path()).read_bytes()==payload
 page.locator('#exFormat').select_option('JPEG')
 with page.expect_download() as d:page.locator('#exConvertButton').click()
 assert Image.open(d.value.path()).size==(32,24)
 page.locator('#exLicense').fill('test-only')
 with page.expect_download() as d:page.locator('#exExport').click()
 inventory=json.loads(Path(d.value.path()).read_text());assert inventory['assets'][0]['license']=='test-only' and not inventory['assets'][0]['training_approved']
 page.locator('#exFile').set_input_files(str(ROOT/'assets/batches/toolchain-0001/test_transient.wav'))
 with page.expect_download() as d:page.locator('#exWav').click()
 with wave.open(str(d.value.path())) as w:assert w.getframerate()==48000 and w.getsampwidth()==2
 for room in ('anim','model','audio','sprite','lighting','level','exchange','designer','motion'):
  page.locator('#tab-'+room).click();assert page.locator('#room-'+room).is_visible()
 page.locator('#moDemo').click()
 assert '96' in page.locator('#moCount').inner_text()
 page.locator('#moNext').click()
 with page.expect_download() as d:page.locator('#moGltf').click()
 assert json.loads(Path(d.value.path()).read_text())['asset']['version']=='2.0'
 page.locator('#tab-designer').click()
 page.locator('[data-add=button]').click()
 page.locator('#gdText').fill('Updated label')
 page.locator('#gdText').press('Tab')
 with page.expect_download() as d:page.locator('#gdExport').click()
 assert json.loads(Path(d.value.path()).read_text())['layers'][-1]['text']=='Updated label'
 page.locator('#studioProduction').click()
 assert page.locator('#prodCenter').is_visible()
 page.locator('#prodTheme').select_option('light')
 assert page.locator('body').evaluate("e=>e.classList.contains('prod-light')")
 page.locator('#prodTheme').select_option('dark')
 with page.expect_download() as d:page.locator('#prodSnapshot').click()
 assert json.loads(Path(d.value.path()).read_text())['schema']=='gdk-workspace-snapshot/1'
 page.locator('#prodAudit').click()
 assert 'REVIEW' in page.locator('#prodAuditResults').inner_text()
 with page.expect_download() as d:page.locator('#prodAuditExport').click()
 assert json.loads(Path(d.value.path()).read_text())['status'] in ('REVIEW','FAIL')
 page.locator('#prodMixFiles').set_input_files(str(ROOT/'assets/batches/toolchain-0001/test_transient.wav'))
 page.locator('#prodMixRender').click()
 page.locator('#prodMixSave:enabled').wait_for(timeout=20000)
 with page.expect_download() as d:page.locator('#prodMixSave').click()
 with wave.open(str(d.value.path())) as w:assert w.getframerate()==48000 and w.getnchannels()==1
 page.locator('#studioWorkspace').click()
 assert page.locator('#wbCenter').is_visible()
 page.locator('#wbProfile').select_option('eco')
 assert page.locator('body').evaluate("e=>e.classList.contains('wb-eco')")
 with page.expect_download() as d:page.locator('#wbExport').click()
 assert json.loads(Path(d.value.path()).read_text())['schema']=='gdk-workbench/1'
 page.locator('#wbAudit').click()
 assert 'independent approval pending' in page.locator('#wbFindings').inner_text()
 page.locator('#wbNavGrid').locator('..').locator('summary').click()
 page.locator('#wbRoute').click()
 assert 'Reachable' in page.locator('#wbRouteStatus').inner_text()
 page.set_viewport_size({'width':375,'height':800})
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 assert not errors,errors
 print('PASS: catalog search, rejection, byte roundtrip, JPEG, inventory, WAV, all 9 rooms, mobile overflow, no JS errors')
 b.close()
