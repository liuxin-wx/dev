/** 用振荡器做出对局音效。浏览器拦截自动播放时，解锁前静默。 */

export function createAudio() {
  let ctx = null;

  function context() {
    if (!ctx) {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return null;
      ctx = new AudioCtx();
    }
    if (ctx.state === "suspended") ctx.resume();
    return ctx;
  }

  function tone(freq, duration, type, volume, delay) {
    const audio = context();
    if (!audio) return;
    const start = audio.currentTime + (delay || 0);
    const osc = audio.createOscillator();
    const gain = audio.createGain();
    osc.type = type || "square";
    osc.frequency.setValueAtTime(freq, start);
    gain.gain.setValueAtTime(volume, start);
    gain.gain.exponentialRampToValueAtTime(0.001, start + duration);
    osc.connect(gain);
    gain.connect(audio.destination);
    osc.start(start);
    osc.stop(start + duration);
  }

  const cues = {
    start() {
      tone(220, 0.08, "square", 0.05, 0);
      tone(330, 0.12, "square", 0.05, 0.09);
    },
    shoot() {
      tone(520, 0.05, "square", 0.04, 0);
    },
    kill() {
      tone(180, 0.12, "sawtooth", 0.06, 0);
      tone(90, 0.18, "square", 0.05, 0.04);
    },
    hurt() {
      tone(240, 0.1, "square", 0.05, 0);
      tone(140, 0.16, "square", 0.05, 0.08);
    },
    next() {
      tone(392, 0.08, "square", 0.05, 0);
      tone(523, 0.12, "square", 0.05, 0.09);
    },
    fail() {
      tone(196, 0.16, "sawtooth", 0.05, 0);
      tone(130, 0.28, "sawtooth", 0.05, 0.14);
    },
    win() {
      tone(392, 0.1, "square", 0.05, 0);
      tone(523, 0.1, "square", 0.05, 0.1);
      tone(659, 0.18, "square", 0.05, 0.2);
    },
  };

  return {
    unlock() {
      context();
    },
    play(name) {
      const cue = cues[name];
      if (!cue) return;
      try {
        cue();
      } catch (err) {
        // 缺音效时动作仍然生效。
      }
    },
  };
}
