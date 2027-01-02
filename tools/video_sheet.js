// Watch a web video as one picture. Paste this into the browser's script tool on a page that plays a video,
// then take ONE screenshot. It pauses and mutes the video, draws evenly spaced frames with their times on a
// canvas over the page, and saves nothing. Run it again with a shorter range to see one move frame by frame.
// Set FROM and TO in seconds (TO = 0 means the end), COUNT = frames, COLS = frames in a row.
await (async () => {
  const FROM = 0, TO = 0, COUNT = 12, COLS = 4;
  const video = [...document.querySelectorAll('video')].sort((a, b) => b.clientWidth - a.clientWidth)[0];
  if (!video || !video.videoWidth) return 'FAIL no video loaded yet: wait, then run again';
  if (document.querySelector('.ad-showing')) return 'FAIL an advert is playing: wait, then run again';
  video.muted = true; video.pause();
  document.getElementById('gdk-video-sheet')?.remove();
  const end = TO || video.duration, rows = Math.ceil(COUNT / COLS);
  const scale = Math.min(innerWidth / (COLS * video.videoWidth), innerHeight / (rows * video.videoHeight));
  const w = Math.floor(video.videoWidth * scale), h = Math.floor(video.videoHeight * scale);
  const sheet = document.createElement('canvas'), pen = sheet.getContext('2d');
  sheet.id = 'gdk-video-sheet'; sheet.width = COLS * w; sheet.height = rows * h;
  let missed = 0;
  for (let i = 0; i < COUNT; i++) {
    const time = FROM + (end - FROM) * (i + 0.5) / COUNT, x = (i % COLS) * w, y = Math.floor(i / COLS) * h;
    const ready = await new Promise(done => {
      const late = setTimeout(() => done(false), 5000);
      video.addEventListener('seeked', () => { clearTimeout(late); setTimeout(() => done(true), 120); }, { once: true });
      video.currentTime = time;
    });
    if (!ready) { missed++; continue; }
    pen.drawImage(video, x, y, w, h);
    pen.font = '14px sans-serif'; pen.fillStyle = '#000'; pen.fillRect(x, y, 52, 18);
    pen.fillStyle = '#ff0'; pen.fillText(time.toFixed(2) + 's', x + 4, y + 14);
  }
  sheet.style.cssText = 'position:fixed;left:0;top:0;z-index:2147483647;background:#000';
  document.body.append(sheet);
  return `${missed ? 'FAIL' : 'OK'} ${COUNT - missed}/${COUNT} frames, ${FROM} to ${end.toFixed(2)} s. Now take one screenshot.`;
})()
