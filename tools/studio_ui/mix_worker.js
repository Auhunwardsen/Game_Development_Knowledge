/* Loaded in a single short-lived worker, never requests network or accesses UI. */
self.onmessage = event => {
  try {
    const m = GDKProduction.mixPCM(event.data.rows, 48000);
    if (m.clipped) throw Error('Mix clips: reduce layer gain. Peak ' + m.sample_peak_dbfs.toFixed(2) + ' dBFS');
    const wav = GDKProduction.wav(m.pcm, 48000);
    self.postMessage({wav, frames:m.pcm.length, peak:m.sample_peak_dbfs}, [wav]);
  } catch (error) {
    self.postMessage({error:String(error.message || error)});
  }
};
