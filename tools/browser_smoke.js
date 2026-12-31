/* Headless Chrome smoke test for the generated studio (V25+).
   Usage: node tools/browser_smoke.js path/to/studio.html [--interact]
   Loads the page, collects console/page errors, reports DOM state, and with --interact
   exercises the keyframe editor (add a key) and the rig panel in the live DOM. */
const { spawn } = require("node:child_process");
const path = require("node:path");
const fs = require("node:fs");
const os = require("node:os");

const CHROME =
  process.env.GDK_CHROME ||
  "C:/Program Files/Google/Chrome/Application/chrome.exe";
const file = path.resolve(process.argv[2] || "studio/modules/regular_workspace.html");
const interact = process.argv.includes("--interact");
const port = 9333 + Math.floor(Math.random() * 400);
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "gdk-chrome-"));

const chrome = spawn(
  CHROME,
  [
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    "--no-first-run",
    "--disable-extensions",
    `--user-data-dir=${profile}`,
    `--remote-debugging-port=${port}`,
    "about:blank",
  ],
  { stdio: "ignore" },
);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function getWs() {
  for (let i = 0; i < 60; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/json/list`);
      const list = await r.json();
      const page = list.find((t) => t.type === "page");
      if (page) return page.webSocketDebuggerUrl;
    } catch {}
    await sleep(200);
  }
  throw new Error("Chrome did not expose a debugging target");
}

(async () => {
  const errors = [];
  try {
    const ws = new WebSocket(await getWs());
    await new Promise((res, rej) => {
      ws.onopen = res;
      ws.onerror = rej;
    });
    let id = 0;
    const pending = new Map();
    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && pending.has(msg.id)) {
        pending.get(msg.id)(msg.result);
        pending.delete(msg.id);
      }
      if (msg.method === "Runtime.exceptionThrown")
        errors.push("exception: " + (msg.params.exceptionDetails.exception?.description || msg.params.exceptionDetails.text || ""));
      if (
        msg.method === "Runtime.consoleAPICalled" &&
        msg.params.type === "error"
      ) {
        errors.push(
          "console.error: " +
            msg.params.args
              .map((a) => a.value || a.description || "")
              .join(" "),
        );
      }
    };
    const send = (method, params = {}) =>
      new Promise((res) => {
        const i = ++id;
        pending.set(i, res);
        ws.send(JSON.stringify({ id: i, method, params }));
      });
    const evalJs = async (expression) => {
      const r = await send("Runtime.evaluate", {
        expression,
        returnByValue: true,
      });
      return r.result && r.result.value;
    };
    await send("Runtime.enable");
    await send("Page.enable");
    await send("Page.navigate", { url: "file:///" + file.replace(/\\/g, "/") });
    await sleep(3500);
    const state = JSON.parse(
      await evalJs(`JSON.stringify({
      rooms: Array.from(document.querySelectorAll('.room')).map(r=>r.id),
      tabs: document.querySelectorAll('.tab').length,
      kfTracks: document.querySelectorAll('#kfTracks .kf-track').length,
      kfPill: (document.getElementById('kfPills')||{}).textContent||'',
      animClip: (document.getElementById('animClipName')||{}).textContent||'',
      wsRooms: Array.from(document.querySelectorAll('.room.ws-room')).map(r=>r.id),
      hasKeyframes: typeof GDKKeyframes !== 'undefined',
      hasRigEdit: typeof GDKRigEdit !== 'undefined',
      hasSources: typeof GDKAssetSources !== 'undefined',
      hasShell: typeof GDKWorkspaceShell !== 'undefined'
    })`),
    );
    let action = null;
    if (interact) {
      action = JSON.parse(await evalJs(`JSON.stringify((function(){
        const scanTab = document.querySelector('.workspace-tab[data-app="creator"][data-workspace="scan"]');
        if (!scanTab) return {ok:false, reason:'merged Image & Capture route missing'};
        scanTab.click();
        const beforeRows = document.querySelectorAll('#meshOutliner > *').length;
        const sample = document.querySelector('#creator-app .scan-sample-btn[data-sample="cobble"]');
        if (!sample) return {ok:false, reason:'Moss Brick sample missing'};
        sample.click();
        const meta = document.getElementById('scanImgMeta')?.textContent || '';
        const resolution = document.getElementById('rngScanRes');
        if (resolution) { resolution.value = resolution.max; resolution.dispatchEvent(new Event('input', {bubbles:true})); }
        const convert = document.getElementById('btnScanToVoxel3D');
        if (!convert) return {ok:false, reason:'voxel conversion action missing', meta};
        convert.click();
        const meshRows = document.querySelectorAll('#meshOutliner > *').length;
        const diag = window.getCreatorDiagnostics?.() || null;
        const center = diag?.bounds ? diag.bounds.min.map((v,i)=>(v+diag.bounds.max[i])*0.5) : [];
        const centered = !!diag && center.length===3 && center.every((v,i)=>Math.abs(v-diag.camTarget[i])<0.001);
        const grounded = !!diag && Math.abs(diag.bounds.min[1]) < 0.001;
        const denseMesh = !!diag && diag.triangles > 30000 && diag.vertices > 65535 && diag.indexBytes === 4;
        return {ok: /100% Silhouette/.test(meta) && meshRows > beforeRows && centered && grounded && denseMesh, meta, beforeRows, meshRows, diag, centered, grounded, denseMesh,
          maxScanResolution: document.getElementById('rngScanRes')?.max || ''};
      })())`));
      if (!action.ok) errors.push('interaction assertion: ' + JSON.stringify(action));
      let exportInfo = null;
      try {
        await send('Page.setDownloadBehavior', { behavior: 'allow', downloadPath: profile });
        await evalJs(`document.getElementById('btnQuickExportGlb')?.click()`);
        let exported = null;
        for (let i = 0; i < 100; i++) {
          const names = fs.readdirSync(profile).filter((name) => name.toLowerCase().endsWith('.glb'));
          if (names.length && !fs.readdirSync(profile).some((name) => name.endsWith('.crdownload'))) {
            exported = path.join(profile, names[0]);
            break;
          }
          await sleep(200);
        }
        if (!exported) throw new Error('GLB download did not complete');
        const bytes = fs.readFileSync(exported);
        const jsonLength = bytes.readUInt32LE(12);
        const gltf = JSON.parse(bytes.subarray(20, 20 + jsonLength).toString('utf8').trim());
        const animatedTarget = gltf.animations?.[0]?.channels?.map((c) => c.target?.node).find((idx) => idx !== undefined && gltf.nodes[idx]?.children?.length);
        let matrixFixture = null;
        if (animatedTarget !== undefined) {
          const matrixDoc = JSON.parse(JSON.stringify(gltf));
          const target = matrixDoc.nodes[animatedTarget];
          const t = target.translation || [0,0,0];
          target.matrix = [0,2,0,0, -2,0,0,0, 0,0,1.5,0, t[0],t[1],t[2],1];
          delete target.translation; delete target.rotation; delete target.scale;
          const jsonRaw = Buffer.from(JSON.stringify(matrixDoc));
          const jsonPad = (4 - jsonRaw.length % 4) % 4;
          const jsonChunk = Buffer.concat([jsonRaw, Buffer.alloc(jsonPad, 0x20)]);
          const binStart = 20 + jsonLength + 8;
          const binLength = bytes.readUInt32LE(20 + jsonLength);
          const binChunk = bytes.subarray(binStart, binStart + binLength);
          const out = Buffer.alloc(12 + 8 + jsonChunk.length + 8 + binChunk.length);
          out.write('glTF', 0, 'ascii'); out.writeUInt32LE(2,4); out.writeUInt32LE(out.length,8);
          out.writeUInt32LE(jsonChunk.length,12); out.writeUInt32LE(0x4E4F534A,16); jsonChunk.copy(out,20);
          const bp = 20 + jsonChunk.length; out.writeUInt32LE(binChunk.length,bp); out.writeUInt32LE(0x004E4942,bp+4); binChunk.copy(out,bp+8);
          const matrixPath = path.join(profile, 'matrix_joint_fixture.glb'); fs.writeFileSync(matrixPath, out);
          matrixFixture = { path: matrixPath, node: animatedTarget };
        }
        const voxel = (gltf.meshes || []).find((mesh) => mesh.name === 'Scanned_3D_Voxel');
        const primitive = voxel && voxel.primitives && voxel.primitives[0];
        const indexAccessor = primitive && gltf.accessors[primitive.indices];
        const posAccessor = primitive && gltf.accessors[primitive.attributes.POSITION];
        const indexView = indexAccessor && gltf.bufferViews[indexAccessor.bufferView];
        const indexStart = indexView ? 20 + jsonLength + 8 + (indexView.byteOffset || 0) + (indexAccessor.byteOffset || 0) : 0;
        let maxDecodedIndex = -1;
        if (indexAccessor && indexAccessor.componentType === 5125 && indexAccessor.count > 65535) {
          for (let i = 0; i < indexAccessor.count; i++) maxDecodedIndex = Math.max(maxDecodedIndex, bytes.readUInt32LE(indexStart + i * 4));
        }
        const indexRangeValid = !!posAccessor && maxDecodedIndex > 65535 && maxDecodedIndex < posAccessor.count;
        exportInfo = { ok: bytes.toString('ascii', 0, 4) === 'glTF' && !!indexAccessor && indexAccessor.componentType === 5125 && indexAccessor.count > 65535 && indexRangeValid,
          bytes: bytes.length, indexComponentType: indexAccessor && indexAccessor.componentType, indexCount: indexAccessor && indexAccessor.count,
          vertexCount: posAccessor && posAccessor.count, maxDecodedIndex, indexRangeValid };
        action.glbExport = exportInfo;
        if (!exportInfo.ok) errors.push('GLB index roundtrip assertion: ' + JSON.stringify(exportInfo));
        if (exportInfo.ok) {
          await send('DOM.enable');
          const { root } = await send('DOM.getDocument', { depth: -1, pierce: true });
          const { nodeId } = await send('DOM.querySelector', { nodeId: root.nodeId, selector: '#hiddenFileInput' });
          if (matrixFixture) {
            const before = JSON.parse(await evalJs(`JSON.stringify(window.getCreatorDiagnostics?.() || null)`));
            await send('DOM.setFileInputFiles', { nodeId, files: [matrixFixture.path] });
            await evalJs(`document.getElementById('hiddenFileInput').dispatchEvent(new Event('change',{bubbles:true}))`);
            await sleep(500);
            const rejected = JSON.parse(await evalJs(`JSON.stringify(window.getCreatorDiagnostics?.() || null)`));
            action.matrixJointReject = { ok: before?.rig?.boneCount === rejected?.rig?.boneCount && /matrix-authored joint rest rotation\/scale is unsupported/i.test(rejected?.lastToast || ''),
              beforeBones: before?.rig?.boneCount, afterBones: rejected?.rig?.boneCount, toast: rejected?.lastToast };
            if (!action.matrixJointReject.ok) errors.push('matrix joint rejection assertion: ' + JSON.stringify(action.matrixJointReject));
          }
          await send('DOM.setFileInputFiles', { nodeId, files: [exported] });
          await evalJs(`document.getElementById('hiddenFileInput').dispatchEvent(new Event('change',{bubbles:true}))`);
          await sleep(2200);
          const roundtrip = JSON.parse(await evalJs(`JSON.stringify(window.getCreatorDiagnostics?.() || null)`));
          const roundtripRows = await evalJs(`document.querySelectorAll('#meshOutliner > *').length`);
          const roundBounds = roundtrip?.groupBounds || roundtrip?.bounds;
          const roundCenter = roundBounds?.min.map((v,i)=>(v+roundBounds.max[i])*0.5) || [];
          const roundCentered = !!roundtrip && roundCenter.every((v,i)=>Math.abs(v-roundtrip.camTarget[i])<0.001);
          const roundGrounded = !!roundtrip && Math.abs(roundBounds.min[1])<0.14;
          const poseComparisons = [];
          const binStart = 20 + jsonLength + 8;
          const readFloatTrack = (accessorId, frame, components) => {
            const acc = gltf.accessors[accessorId], view = gltf.bufferViews[acc.bufferView];
            const start = binStart + (view.byteOffset || 0) + (acc.byteOffset || 0) + frame * components * 4;
            return Array.from({length:components}, (_,i)=>bytes.readFloatLE(start + i * 4));
          };
          const animation0 = (gltf.animations || [])[0];
          for (const sourceId of ['pelvis','arm_R','hand_R','toe_L','weapon_R']) {
            const nodeIndex = (gltf.nodes || []).findIndex(n=>n.name===sourceId);
            const importedEntry = Object.entries(roundtrip?.importedPoseSamples || {}).find(([id])=>id.endsWith('_'+sourceId));
            const channels = (animation0?.channels || []).filter(c=>c.target?.node===nodeIndex);
            const rotation = channels.find(c=>c.target.path==='rotation'), translation = channels.find(c=>c.target.path==='translation');
            if (nodeIndex < 0 || !importedEntry || !rotation || !translation) {
              poseComparisons.push({ sourceId, ok:false, reason:'missing source/imported animation channel' }); continue;
            }
            let maxRotationErrorDeg = 0, maxTranslationErrorM = 0;
            for (const frame of [0,48,84]) {
              const [x,y,z,w] = readFloatTrack(animation0.samplers[rotation.sampler].output, frame, 4);
              const m1=2*(x*y+z*w),m5=1-2*(x*x+z*z),m8=2*(x*z+y*w),m9=2*(y*z-x*w),m10=1-2*(x*x+y*y);
              const expected={rx:Math.asin(Math.max(-1,Math.min(1,-m9)))*180/Math.PI,ry:Math.atan2(m8,m10)*180/Math.PI,rz:Math.atan2(m1,m5)*180/Math.PI};
              const got=importedEntry[1][String(frame)]||{};
              for(const field of ['rx','ry','rz'])maxRotationErrorDeg=Math.max(maxRotationErrorDeg,Math.abs(expected[field]-(got[field]||0)));
              const tr=readFloatTrack(animation0.samplers[translation.sampler].output,frame,3),rest=gltf.nodes[nodeIndex].translation||[0,0,0];
              maxTranslationErrorM=Math.max(maxTranslationErrorM,Math.abs(tr[1]-rest[1]-(got.ty||0)),Math.abs(tr[2]-rest[2]-(got.tz||0)));
            }
            poseComparisons.push({ sourceId, importedId:importedEntry[0], maxRotationErrorDeg, maxTranslationErrorM,
              ok:maxRotationErrorDeg<=0.05 && maxTranslationErrorM<=0.0001 });
          }
          const sampledPoseRoundtrip = poseComparisons.length >= 4 && poseComparisons.every(p=>p.ok);
          action.glbImport = { ok: !!roundtrip && roundtrip.indexBytes === 4 && roundtrip.vertices > 65535 && roundtripRows > action.meshRows && roundCentered && roundGrounded,
            meshRows: action.meshRows, roundtripRows, roundCentered, roundGrounded,
            rig: roundtrip?.rig, keyframeFrames: roundtrip?.keyframeFrames, poseComparisons, sampledPoseRoundtrip, diag: roundtrip };
          action.glbImport.ok = action.glbImport.ok && (roundtrip?.rig?.boneCount || 0) > (action.diag?.rig?.boneCount || 0)
            && (roundtrip?.rig?.handDigitBones || 0) >= 28 && (roundtrip?.rig?.toeDigitBones || 0) >= 26
            && (roundtrip?.rig?.animatedHandDigits || 0) >= 10 && (roundtrip?.rig?.animatedToeDigits || 0) >= 8 && sampledPoseRoundtrip;
          if (!action.glbImport.ok) errors.push('GLB import roundtrip assertion: ' + JSON.stringify(action.glbImport));
        }
      } catch (error) {
        errors.push('GLB export check: ' + String(error));
      }
    }
    if (process.argv.includes("--web-media")) {
      const waitDiag = async (predicate, timeoutMs = 12000) => {
        const end = Date.now() + timeoutMs;
        let latest = null;
        while (Date.now() < end) {
          try { latest = JSON.parse(await evalJs(`JSON.stringify(window.getCreatorDiagnostics?.() || null)`)); }
          catch {}
          if (latest && predicate(latest)) return latest;
          await sleep(200);
        }
        return latest;
      };
      const imageUrl = 'https://upload.wikimedia.org/wikipedia/commons/b/b1/Animation_Image.png';
      const videoUrl = 'https://upload.wikimedia.org/wikipedia/commons/c/c9/Sample_Flash_Animation.webm';
      const secondVideoUrl = 'https://upload.wikimedia.org/wikipedia/commons/a/a5/Falling_man.webm';
      const audioUrl = 'https://upload.wikimedia.org/wikipedia/commons/0/0f/Sample2.wav';
      const openCreatorWorkspace = async (category, key) => evalJs(`(function(){
        const c=Array.from(document.querySelectorAll('.category-tab')).find(t=>t.textContent.trim()===${JSON.stringify(category)});
        if(!c)return false;c.click();const t=document.querySelector('.workspace-tab[data-app="creator"][data-workspace="${key}"]');
        if(!t)return false;t.click();return document.getElementById('creator-app').classList.contains('active');
      })()`);
      const fetchUrl = async (url) => evalJs(`(function(){const i=document.getElementById('inpWebAssetUrl');i.value=${JSON.stringify(url)};i.dispatchEvent(new Event('input',{bubbles:true}));document.getElementById('btnFetchWebUrl').click();return true;})()`);

      const imageRoute = await openCreatorWorkspace('Create','scan');
      await fetchUrl(imageUrl);
      const image = await waitDiag(d => /Animation_Image\.png/.test(d.scanLabel));
      const rightsPending = !!image?.webRights && image.webRights.sourceCount === 1 && !image.webRights.exportAllowed
        && !!image.webRights.sources?.[0]?.sha256 && image.webRights.sources[0].sourceUrl === imageUrl;
      await evalJs(`document.getElementById('btnQuickExportGlb').click()`);
      const blocked = await waitDiag(d => /Export blocked: verify exact license/i.test(d.lastToast));
      await evalJs(`(function(){document.getElementById('webRightsAuthor').value='VideoAnimation';document.getElementById('webRightsLicenseId').value='CC0 1.0 Universal';document.getElementById('webRightsLicenseUrl').value='https://commons.wikimedia.org/wiki/File:Animation_Image.png';document.getElementById('webRightsModification').checked=true;document.getElementById('webRightsRedistribution').checked=true;document.getElementById('btnConfirmWebRights').click();return true;})()`);
      const rightsRecorded = await waitDiag(d => d.webRights?.exportAllowed === true && d.webRights?.sources?.[0]?.rightsVerified === true);
      const confirmWebRights = async (author, licenseUrl) => {
        await evalJs(`(function(){document.getElementById('webRightsAuthor').value=${JSON.stringify(author)};document.getElementById('webRightsLicenseId').value='CC0 1.0 Universal';document.getElementById('webRightsLicenseUrl').value=${JSON.stringify(licenseUrl)};document.getElementById('webRightsModification').checked=true;document.getElementById('webRightsRedistribution').checked=true;document.getElementById('btnConfirmWebRights').click();return true;})()`);
        return waitDiag(d => d.webRights?.sources?.length >= 1 && d.webRights.sources[d.webRights.sources.length-1]?.rightsVerified === true);
      };
      const imageBefore = await evalJs(`document.querySelectorAll('#meshOutliner > *').length`);
      await evalJs(`document.getElementById('btnScanToCutout2D').click();document.getElementById('btnScanToInflated3D').click()`);
      const imageAfter = await evalJs(`document.querySelectorAll('#meshOutliner > *').length`);
      const imageResult = { ok: !!imageRoute && !!image && image.scanForegroundRatio > 0.01 && imageAfter >= imageBefore + 2 && /Loaded image/.test(image.lastToast)
          && rightsPending && !!blocked && !!rightsRecorded,
        imageRoute, scanLabel: image && image.scanLabel, foregroundRatio: image && image.scanForegroundRatio, lastToast: image && image.lastToast,
        beforeRows: imageBefore, afterRows: imageAfter, rightsPending, rightsBlockedExport: /Export blocked: verify exact license/i.test(blocked?.lastToast||''),
        rightsRecorded: !!rightsRecorded, sourceHash: rightsRecorded?.webRights?.sources?.[0]?.sha256 };
      if (!imageResult.ok) errors.push('web image → 2D/3D pipeline: ' + JSON.stringify(imageResult));
      const spriteBefore = await waitDiag(d => !!d.sprite);
      await evalJs(`window.setCreatorWorkspace('paint');document.getElementById('btnBakeSprites').click()`);
      const sprite = await waitDiag(d => d.sprite?.width > 0 && /Baked/.test(d.sprite.meta));
      const spriteResult = { ok: !!sprite && sprite.sprite.width > 0 && sprite.sprite.height > 0 && sprite.sprite.alphaPixels > 0 && sprite.sprite.meta !== spriteBefore?.sprite?.meta,
        beforeMeta: spriteBefore && spriteBefore.sprite.meta, sprite: sprite && sprite.sprite };
      if (!spriteResult.ok) errors.push('web image → HD-2D sprite strip pipeline: ' + JSON.stringify(spriteResult));

      await fetchUrl(videoUrl);
      const video = await waitDiag(d => d.video?.loaded && d.video.readyState >= 2);
      const videoRights = await confirmWebRights('H0iadfpwijdf','https://commons.wikimedia.org/wiki/File:Sample_Flash_Animation.webm');
      const framesBefore = video && video.keyframeFrames;
      const signatureBefore = video && video.keyframeSignature;
      await evalJs(`document.getElementById('btnExtractVideoMotion').click()`);
      const tracked = await waitDiag(d => d.video?.loaded && d.keyframeFrames > framesBefore, 15000);
      const videoResult = { ok: !!tracked && tracked.keyframeSignature !== signatureBefore && tracked.gateFailures?.length === 0 && /Loaded video/.test(video.lastToast) && !!videoRights,
        video: tracked && tracked.video, framesBefore, framesAfter: tracked && tracked.keyframeFrames,
        signatureChanged: tracked && tracked.keyframeSignature !== signatureBefore, loadToast: video && video.lastToast,
        gateFailures: tracked && tracked.gateFailures, rightsRecorded: !!videoRights };
      if (!videoResult.ok) errors.push('web video → rig animation pipeline: ' + JSON.stringify(videoResult));

      await fetchUrl(secondVideoUrl);
      const secondVideo = await waitDiag(d => d.video?.loaded && d.video.readyState >= 2 && /Falling_man\.webm/.test(d.lastToast), 15000);
      const secondVideoRights = await confirmWebRights('Salmanamjad053','https://commons.wikimedia.org/wiki/File:Falling_man.webm');
      const secondFramesBefore = secondVideo && secondVideo.keyframeFrames;
      const secondSignatureBefore = secondVideo && secondVideo.keyframeSignature;
      await evalJs(`document.getElementById('btnExtractVideoMotion').click()`);
      const secondTracked = await waitDiag(d => d.motionQuality?.sourceName === 'Falling_man.webm' && d.motionQuality.framesSampled > 1, 30000);
      await evalJs(`document.getElementById('btnQuickExportGlb').click()`);
      await sleep(500);
      await send('Page.reload', { ignoreCache: true });
      await sleep(3200);
      const restoredPendingMotion = await waitDiag(d => d.motionQuality?.sourceName === 'Falling_man.webm'
        && d.motionQuality.requiresReview && !d.motionReviewApproved, 8000);
      await evalJs(`(() => {document.querySelector('.category-tab')?.click();document.querySelector('.workspace-tab[data-app="creator"][data-workspace="scan"]')?.click();document.querySelector('#scanSubTabs button[data-stab="vid"]')?.click();window.syncCreatorVideoReviewUi?.();return true})()`);
      await evalJs(`document.getElementById('btnApproveVideoMotion')?.scrollIntoView({block:'center'})`);
      await sleep(250);
      const restoredReviewUi = await evalJs(`(() => {const b=document.getElementById('btnApproveVideoMotion'),s=document.getElementById('vidReviewStatus'),r=b?.getBoundingClientRect(),hit=r&&document.elementFromPoint(r.left+r.width/2,r.top+r.height/2),d=document.getElementById('subDrawer'),dr=d?.getBoundingClientRect();return {visible:!!b&&getComputedStyle(b).display!=='none',reachable:!!r&&r.width>0&&r.height>0&&(hit===b||b.contains(hit)),inline:b?.style.display||'',disabled:!!b?.disabled,status:s?.textContent||'',rect:r&&[r.left,r.top,r.width,r.height],hit:hit&&(hit.tagName+'#'+hit.id+'.'+hit.className),drawerRect:dr&&[dr.left,dr.top,dr.width,dr.height],pane:getComputedStyle(document.getElementById('paneScanVid')).display,drawer:getComputedStyle(document.getElementById('drawerScan')).display,root:getComputedStyle(document.getElementById('creator-app')).display,selected:document.querySelector('.workspace-tab[aria-selected=true]')?.textContent||''}})()`);
      await evalJs(`document.getElementById('btnQuickExportGlb').click()`);
      const reviewGate = await waitDiag(d => d.motionQuality?.requiresReview && !d.motionReviewApproved
        && !d.productionExportAllowed && /Export blocked: review the estimated video retarget/i.test(d.lastToast));
      const secondVideoQuality = secondTracked?.motionQuality || null;
      if (restoredReviewUi?.visible) await evalJs(`document.getElementById('btnApproveVideoMotion').click()`);
      const reviewedMotion = await waitDiag(d => d.motionReviewApproved && d.productionExportAllowed, 5000);
      const videoAccuracyResult = { ok: !!secondTracked && secondTracked.keyframeSignature !== secondSignatureBefore
          && !!secondVideoRights && !!restoredPendingMotion && restoredReviewUi?.visible && restoredReviewUi?.reachable
          && /review required before export/i.test(restoredReviewUi?.status||'') && !!reviewGate && !!reviewedMotion && secondVideoQuality?.framesSampled >= 10
          && secondVideoQuality?.coverageRatio >= 0 && secondVideoQuality?.coverageRatio <= 1
          && secondVideoQuality?.averageTrackingScore >= 0 && secondVideoQuality?.averageTrackingScore <= 1
          && secondVideoQuality?.loopClosureError <= 0.001 && secondVideoQuality?.signalSpan > 0.001,
        loaded: !!secondVideo, framesBefore: secondFramesBefore, framesAfter: secondTracked?.keyframeFrames,
        rightsRecorded: !!secondVideoRights, reviewPendingRestored: !!restoredPendingMotion,
        reviewButtonRestored: !!restoredReviewUi?.visible, reviewButtonReachable: !!restoredReviewUi?.reachable,
        restoredReviewUi, reviewGatePassed: !!reviewGate, reviewApprovalPassed: !!reviewedMotion,
        quality: secondVideoQuality, source: secondVideo && secondVideo.lastToast };
      if (!videoAccuracyResult.ok) errors.push('secondary licensed video quality/review gate: ' + JSON.stringify(videoAccuracyResult));

      const audioRoute = await openCreatorWorkspace('Audio','audio');
      const audioBefore = tracked;
      await fetchUrl(audioUrl);
      const audio = await waitDiag(d => d.audioSamples > audioBefore.audioSamples && d.audioCues > audioBefore.audioCues, 15000);
      const audioRights = await confirmWebRights('Vanitha.05','https://commons.wikimedia.org/wiki/File:Sample2.wav');
      const audioResult = { ok: !!audioRoute && !!audio && audio.audioSamples > audioBefore.audioSamples && audio.audioSampleRate === 48000 && audio.audioCues > audioBefore.audioCues && /Extracted & Tier-1 cleaned audio/.test(audio.lastToast) && !!audioRights,
        audioRoute, samplesBefore: audioBefore.audioSamples, samples: audio && audio.audioSamples,
        sampleRate: audio && audio.audioSampleRate, cuesBefore: audioBefore.audioCues, cues: audio && audio.audioCues,
        lastToast: audio && audio.lastToast, rightsRecorded: !!audioRights };
      if (!audioResult.ok) errors.push('web audio → effect cue pipeline: ' + JSON.stringify(audioResult));
      const rigCases = await evalJs(`JSON.stringify((function(){
        const sel=document.getElementById('presetSelect'),load=document.getElementById('btnLoadPreset');
        const run=kind=>{sel.value=kind;load.click();return window.getCreatorDiagnostics?.()||null;};
        const fighterDiag=run('fighter'),fighter=fighterDiag?.rig||null,digitSegments=fighterDiag?.digitSegments||null;
        const digitigrade=run('digitigrade_biped')?.rig||null,unguligrade=run('unguligrade_biped')?.rig||null,wolf=run('wolf')?.rig||null,drake=run('drake')?.rig||null,serpentine=run('serpentine')?.rig||null,hexapod=run('hexapod')?.rig||null,centaur=run('centaur')?.rig||null,mechWalker=run('mech_walker')?.rig||null,boss=run('boss')?.rig||null;
        return {fighter,digitSegments,digitigrade,unguligrade,wolf,drake,serpentine,hexapod,centaur,mechWalker,boss};
      })())`);
      const rig = JSON.parse(rigCases);
      const rigResult = { ok: rig.fighter?.handDigitBones>=28 && rig.fighter?.toeDigitBones>=26 && rig.fighter?.ballJoints===2 && rig.fighter?.animatedHandDigits>=20 && rig.fighter?.animatedToeDigits>=20
          && rig.digitSegments?.meshCount===54 && rig.digitSegments?.boundDigitBones===54 && rig.digitSegments?.poseMovedCount===54
          && rig.digitigrade?.handDigitBones>=28 && rig.digitigrade?.clawDigitBones>=12 && rig.digitigrade?.animatedClaws>=8
          && rig.unguligrade?.handDigitBones>=28 && rig.unguligrade?.hoofJoints===4 && rig.unguligrade?.animatedHoofJoints>=4
          && rig.wolf?.pawDigitBones>=32 && rig.wolf?.animatedPawDigits>=24
          && rig.drake?.talonDigitBones>=24 && rig.drake?.animatedTalons>=18
          && rig.serpentine?.bodySegments>=10 && rig.serpentine?.animatedBodySegments>=8
          && rig.hexapod?.distalLegJoints>=6 && rig.hexapod?.animatedDistalLegJoints>=6
          && rig.centaur?.handDigitBones>=28 && rig.centaur?.animatedHandDigits>=20 && rig.centaur?.equineHoofJoints===8 && rig.centaur?.animatedEquineHoofJoints>=8
          && rig.mechWalker?.toeClampBones>=2 && rig.mechWalker?.animatedToeClamps>=2
          && rig.boss?.handDigitBones>=28 && rig.boss?.toeDigitBones>=26 && rig.boss?.animatedHandDigits>=20 && rig.boss?.animatedToeDigits>=20
          && Object.entries(rig).filter(([key])=>key!=='digitSegments').every(([,r])=>r?.hierarchyErrors===0),
        archetypes: rig };
      if (!rigResult.ok) errors.push('humanoid and creature joint/movement coverage: ' + JSON.stringify(rigResult));
      const rightsBeforeReload = JSON.parse(await evalJs(`JSON.stringify(window.getCreatorDiagnostics?.()?.webRights || null)`));
      await send('Page.reload', { ignoreCache: true });
      await sleep(3200);
      const rightsAfterReload = JSON.parse(await evalJs(`JSON.stringify(window.getCreatorDiagnostics?.()?.webRights || null)`));
      const rightsPersistence = { ok: !!rightsAfterReload && rightsAfterReload.sourceCount === rightsBeforeReload?.sourceCount
          && rightsAfterReload.sourceCount === 4 && rightsAfterReload.exportAllowed
          && rightsAfterReload.sources.every(r=>!!r.sha256 && r.rightsVerified),
        before: rightsBeforeReload && {sourceCount:rightsBeforeReload.sourceCount,exportAllowed:rightsBeforeReload.exportAllowed},
        after: rightsAfterReload && {sourceCount:rightsAfterReload.sourceCount,exportAllowed:rightsAfterReload.exportAllowed,
          hashesPresent:rightsAfterReload.sources.every(r=>!!r.sha256),recordsVerified:rightsAfterReload.sources.every(r=>r.rightsVerified)} };
      if (!rightsPersistence.ok) errors.push('web source rights persistence: ' + JSON.stringify(rightsPersistence));
      const mediaAction = { image: imageResult, sprite: spriteResult, video: videoResult, videoAccuracy: videoAccuracyResult, audio: audioResult, rig: rigResult, rightsPersistence };
      if (action) action.webMedia = mediaAction;
      else console.log(JSON.stringify({ webMedia: mediaAction }));
    }
    console.log(
      JSON.stringify(
        { ok: errors.length === 0, errors, state, action },
        null,
        2,
      ),
    );
    ws.close();
  } catch (e) {
    console.log(
      JSON.stringify(
        { ok: false, errors: errors.concat(String(e)), state: null },
        null,
        2,
      ),
    );
    process.exitCode = 1;
  } finally {
    chrome.kill();
    try {
      fs.rmSync(profile, { recursive: true, force: true });
    } catch {}
  }
})();
