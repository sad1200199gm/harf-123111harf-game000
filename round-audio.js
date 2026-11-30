/* Original game music and cues, synthesized on the device with Web Audio. */
(() => {
  'use strict';
  const musicButton = document.getElementById('harfMusicToggle');
  if (!musicButton) return;
  const key = 'harf-123111harf-:music-' + musicButton.dataset.screen;
  let musicOn = true, effectsOn = true;
  try { musicOn = localStorage.getItem(key) !== 'muted'; } catch (_) {}
  let context, musicBus, fxBus, timer, round = null, phase, deadline = 0;
  let lastSync = 0, lastTick = 11, nextBeat = 0, step = 0, musicPlaying = false;
  const melody = [72,76,79,76,74,76,81,79,71,74,77,74,72,74,79,77, 69,72,76,72,71,72,79,76,67,71,74,71,69,71,77,79];
  const bass = [48,43,45,43];
  function gain(value) {
    const node = context.createGain(); node.gain.value = value; node.connect(context.destination); return node;
  }
  function volume(bus, value) {
    if (bus) bus.gain.setTargetAtTime(value, context.currentTime, 0.018);
  }
  function tone(bus, note, at, duration, peak, type = 'triangle', endHz) {
    const osc = context.createOscillator(), amp = context.createGain();
    const hz = 440 * 2 ** ((note - 69) / 12);
    osc.type = type;
    osc.frequency.setValueAtTime(hz, at);
    if (endHz) osc.frequency.exponentialRampToValueAtTime(endHz, at + duration * .72);
    amp.gain.setValueAtTime(.0001, at);
    amp.gain.exponentialRampToValueAtTime(peak, at + .01);
    amp.gain.exponentialRampToValueAtTime(.0001, at + duration);
    osc.connect(amp); amp.connect(bus);
    osc.onended = () => { osc.disconnect(); amp.disconnect(); };
    osc.start(at); osc.stop(at + duration + .01);
  }
  const cues = {
    start: [[0,72,.12],[.11,79,.16],[.24,84,.28]],
    correct: [[0,76,.12],[.09,83,.14],[.18,88,.24]],
    wrong: [[0,53,.14],[.12,46,.20]],
    win: [[0,60,.23],[.13,64,.23],[.26,67,.26],[.41,72,.65],[.41,76,.65],[.41,79,.66],[.41,48,.64]],
    end: [[0,67,.22],[.17,60,.33]],
  };
  const audioReady = () => context && context.state === 'running';
  function cue(type, delay = 0, seconds) {
    if (!effectsOn || !audioReady() || document.hidden) return;
    const now = context.currentTime + .025 + delay;
    if (type === 'tick') {
      tone(fxBus, seconds <= 3 ? 88 : 81, now, .15, .15, 'sine');
      return;
    }
    for (const [start, note, length] of (cues[type] || [])) {
      tone(fxBus, note, now + start, length, type === 'win' ? .21 : .22,
           type === 'wrong' ? 'sine' : 'triangle');
    }
  }
  function stopMusic() {
    if (musicPlaying) { musicPlaying = false; volume(musicBus, 0); }
    nextBeat = 0;
  }
  function pump() {
    const now = performance.now();
    if (!audioReady() || document.hidden || phase !== 'question' || deadline <= now || now - lastSync > 3200) {
      stopMusic(); return;
    }
    const seconds = Math.ceil((deadline - now) / 1000);
    if (seconds <= 10 && seconds < lastTick) { lastTick = seconds; cue('tick', 0, seconds); }
    if (!musicOn) { stopMusic(); return; }
    if (!musicPlaying) { musicPlaying = true; volume(musicBus, 1); }
    const audioNow = context.currentTime;
    if (!nextBeat || nextBeat < audioNow) nextBeat = audioNow + .035;
    while (nextBeat < audioNow + .12) {
      const i = step % 8;
      tone(musicBus, melody[step % melody.length], nextBeat, .15, i % 2 ? .032 : .055);
      if (i % 2 === 0) tone(musicBus, bass[Math.floor(step / 8) % bass.length] + (i === 6 ? 7 : 0), nextBeat, .21, .11, 'sine');
      if (i === 0 || i === 4) tone(musicBus, 43, nextBeat, .16, .15, 'sine', 42);
      if (i === 2 || i === 6) tone(musicBus, 61, nextBeat, .075, .07, 'triangle', 105);
      nextBeat += .215; step++;
    }
  }
  function state(view, latency = 0) {
    if (!view) { phase = null; round = null; stopMusic(); return; }
    const now = performance.now();
    const id = view.soundId || String(view.round);
    const previous = phase, sameRound = round === id;
    if (sameRound && previous === 'revealed' && view.phase !== 'revealed') return;
    if (!sameRound) {
      stopMusic(); lastTick = 11; step = 0; round = id;
      if (view.phase === 'count' || (previous != null && view.phase === 'question')) cue('start');
    }
    phase = view.phase; lastSync = now;
    deadline = now + Math.max(0, Number(view.msLeft || 0) - Math.max(0, latency) / 2);
    if (phase !== 'question') stopMusic();
    if (sameRound && ['count','question'].includes(previous) && phase === 'revealed') {
      if (view.winner) { cue('correct'); cue('win', .49); }
      else cue('end');
    }
    pump();
  }
  function effects(enabled) { effectsOn = Boolean(enabled); volume(fxBus, effectsOn ? .6 : 0); }
  function unlock(e) {
    if (e && !e.isTrusted) return;
    const Audio = window.AudioContext || window.webkitAudioContext;
    if (!Audio || (!musicOn && !effectsOn)) return;
    try {
      if (!context) { context = new Audio(); musicBus = gain(0); fxBus = gain(effectsOn ? .6 : 0); }
      if (context.state !== 'running') context.resume().then(pump).catch(() => {});
      if (!timer) timer = window.setInterval(pump, 45);
    } catch (_) { /* Unsupported or blocked audio must not interrupt the game. */ }
  }
  function paintButton() {
    musicButton.textContent = musicOn ? '🎵 كتم الموسيقى' : '🎵 تشغيل الموسيقى';
    musicButton.setAttribute('aria-pressed', String(musicOn));
  }
  musicButton.addEventListener('click', e => {
    musicOn = !musicOn; paintButton();
    try { localStorage.setItem(key, musicOn ? 'on' : 'muted'); } catch (_) {}
    if (musicOn) unlock(e); else stopMusic();
    pump();
  });
  document.addEventListener('pointerdown', unlock, true);
  document.addEventListener('keydown', unlock, true);
  document.addEventListener('click', unlock, true);
  document.addEventListener('visibilitychange', () => { if (document.hidden) stopMusic(); });
  window.addEventListener('pagehide', stopMusic);
  paintButton();
  function result(reply) {
    if (reply.correct && reply.harf && (reply.harf.soundId || String(reply.harf.round)) === round) state(reply.harf);
    else if (reply.correct === false && reply.soundId === round) cue('wrong');
  }
  window.HarfAudio = {state, effects, result};
})();
