/*
 * SILENCE — measurement module.
 *
 * Every number the film puts on screen comes out of this file, and everything in
 * this file comes out of waveform.json, which `audio2.py` measured from
 * master.wav. There is no invented data in the film.
 *
 * Exposes window.MEASURE.
 */
(function () {
  "use strict";

  var D = null;          // the raw waveform.json
  var N = 0;             // buckets
  var per = 0;           // samples of master per bucket
  var SR = 48000;

  function init(data) {
    D = data;
    N = D.buckets;
    SR = D.sr;
    per = Math.floor(D.dur * SR / N);
    return M;
  }

  // ---------------------------------------------------------------- helpers
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }

  function idx(t) { return clamp(Math.round(t / D.dur * N), 0, N - 1); }

  /** the loudest bucket in a window, 0..1 of the master's own peak */
  function peakIn(t0, t1) {
    var a = idx(t0), b = Math.max(a + 1, idx(t1));
    var m = 0;
    for (var i = a; i < b; i++) if (D.peak[i] > m) m = D.peak[i];
    return m;
  }

  /** true RMS of the master over a window, in dBFS */
  function rmsDb(t0, t1) {
    var a = idx(t0), b = Math.max(a + 1, idx(t1));
    var s = 0;
    for (var i = a; i < b; i++) { var e = D.energy[i]; s += e * e; }
    var r = Math.sqrt(s / (b - a));
    return 20 * Math.log10(Math.max(r, 1e-9));
  }

  /** peak of the master over a window, in dBFS (the true peak is 0.82) */
  function peakDb(t0, t1) {
    var p = peakIn(t0, t1) * 0.82;
    return 20 * Math.log10(Math.max(p, 1e-9));
  }

  /** a bucket count sounding at t: how many of the eight bands are above a floor */
  function bandsAt(t, floor) {
    var i = idx(t), n = 0;
    for (var b = 0; b < D.bands.length; b++) if (D.bands[b][i] > (floor || 0.18)) n++;
    return n;
  }

  /** how many of the ten parts are audible at t — the film's real "voice count" */
  function partsAt(t, floorDb) {
    var i = idx(t), n = 0;
    for (var k in D.stems) {
      if (!Object.prototype.hasOwnProperty.call(D.stems, k)) continue;
      var db = D.stem_db[k];
      if (db > (floorDb == null ? -60 : floorDb) && D.stems[k][i] > 0.12) n++;
    }
    return n;
  }

  /** total audible parts across the whole film, for the claim */
  function totalParts() {
    var n = 0;
    for (var k in D.stems) if (D.stem_db[k] > -60) n++;
    return n;
  }

  /** the frame where the master is loudest */
  function climax() {
    var best = 0, at = 0;
    for (var i = 0; i < N; i++) if (D.energy[i] > best) { best = D.energy[i]; at = i; }
    return { t: at / N * D.dur, db: 20 * Math.log10(Math.max(best, 1e-9)) };
  }

  /** the longest run below a threshold, in the given window */
  function longestSilence(t0, t1, threshDb) {
    var a = idx(t0), b = idx(t1), best = 0, run = 0;
    var th = Math.pow(10, threshDb / 20);
    for (var i = a; i < b; i++) {
      if (D.energy[i] < th) { run++; if (run > best) best = run; } else run = 0;
    }
    return best / N * D.dur;
  }

  var M = {
    init: init,
    get data() { return D; },
    N: function () { return N; },
    peakIn: peakIn,
    rmsDb: rmsDb,
    peakDb: peakDb,
    bandsAt: bandsAt,
    partsAt: partsAt,
    totalParts: totalParts,
    climax: climax,
    longestSilence: longestSilence,
  };
  window.MEASURE = M;
})();
