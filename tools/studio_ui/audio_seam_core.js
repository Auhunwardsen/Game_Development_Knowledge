/* V26 loop-seam and phase-continuity test for looping audio.
   Pure and DOM-free. Measures the boundary between the end and the start of a loop so a
   "loop" cue gets a real seam check instead of a deferred note.
   It cannot judge musical/sound quality; it only reports the measured jump and drift. */
const GDKAudioSeam = (() => {
  "use strict";
  const finite = (v) => typeof v === "number" && Number.isFinite(v);

  /* samples: mono float array in [-1, 1]. Limits are explicit and conservative. */
  function analyze(samples, sampleRate, opts = {}) {
    if (
      !Array.isArray(samples) &&
      !(samples && typeof samples.length === "number")
    )
      throw Error("samples must be an array-like of mono floats");
    const n = samples.length;
    if (n < 32) throw Error("Loop is too short to measure a seam");
    if (!finite(sampleRate) || sampleRate <= 0)
      throw Error("Invalid sample rate");
    const sr = opts.sampleRate || sampleRate;
    const window = Math.max(1, Math.round(((opts.windowMs || 2) * sr) / 1000));
    const w = Math.min(window, Math.floor(n / 2));

    const first = samples[0],
      last = samples[n - 1];
    const seamJump = Math.abs(first - last);
    /* RMS of the first and last small windows to see if the seam sits near a discontinuity. */
    let headRms = 0,
      tailRms = 0;
    for (let i = 0; i < w; i++) {
      headRms += samples[i] * samples[i];
      tailRms += samples[n - 1 - i] * samples[n - 1 - i];
    }
    headRms = Math.sqrt(headRms / w);
    tailRms = Math.sqrt(tailRms / w);
    /* Peak amplitude in the loop, for a relative seam measurement. */
    let peak = 0;
    for (let i = 0; i < n; i++) peak = Math.max(peak, Math.abs(samples[i]));
    const seamRelative = peak > 1e-9 ? seamJump / peak : 0;
    /* Zero-crossing continuity: the sign of the slope at the seam. */
    const headSlope = samples[Math.min(1, n - 1)] - samples[0];
    const tailSlope = samples[n - 1] - samples[n - 2];
    const slopeReversal = headSlope * tailSlope < 0;

    const fails = [],
      review = [],
      pass = [];
    /* A hard jump larger than 5% of peak is a likely click; at the seam a jump is normal
       for many loops, so this is a review signal unless the jump is extreme. */
    if (seamAbsolute(seamJump, peak))
      fails.push("Seam jump is extreme vs peak: " + seamJump.toFixed(4));
    else if (seamRelative > 0.05)
      review.push(
        "Seam step " +
          (seamRelative * 100).toFixed(1) +
          "% of peak; audition for a click",
      );
    else pass.push("Seam step within 5% of peak");
    if (slopeReversal && seamRelative > 0.02)
      review.push("Slope reverses across the seam; possible click");
    const status = fails.length ? "FAIL" : review.length ? "REVIEW" : "PASS";
    return {
      schema: "gdk-audio-seam/1",
      status,
      sample_count: n,
      sample_rate: sr,
      duration_s: n / sr,
      seam_jump: seamJump,
      seam_relative: seamRelative,
      seam_peak_ratio: seamAbsolute(seamJump, peak)
        ? "extreme"
        : seamRelative > 0.05
          ? "review"
          : "ok",
      head_rms: headRms,
      tail_rms: tailRms,
      head_tail_rms_ratio: tailRms > 1e-9 ? headRms / tailRms : null,
      slope_reversal: slopeReversal,
      failures: fails,
      review,
      passed: pass,
      notes: [
        "Measures the loop boundary only; musical/sound quality is not judged.",
        "phase continuity is a property of the seam step and slope, not a proof of zero click.",
      ],
    };
  }
  function seamAbsolute(jump, peak) {
    return peak > 1e-9 ? jump / peak > 0.75 : jump > 0.5;
  }

  return { analyze };
})();
if (typeof module !== "undefined" && module.exports)
  module.exports = GDKAudioSeam;
