/** 轻一点的消除音。浏览器拦截自动播放时，解锁前静默。 */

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
    osc.type = type || "triangle";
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
      tone(523, 0.08, "triangle", 0.04, 0);
      tone(659, 0.12, "triangle", 0.04, 0.08);
    },
    tap() {
      tone(620, 0.05, "triangle", 0.035, 0);
    },
    match() {
      tone(523, 0.08, "triangle", 0.045, 0);
      tone(659, 0.09, "triangle", 0.045, 0.06);
      tone(784, 0.14, "triangle", 0.04, 0.12);
    },
    bump() {
      tone(180, 0.08, "sine", 0.03, 0);
    },
    out() {
      tone(440, 0.07, "triangle", 0.035, 0);
      tone(330, 0.09, "triangle", 0.03, 0.06);
    },
    shuffle() {
      tone(392, 0.06, "triangle", 0.035, 0);
      tone(494, 0.06, "triangle", 0.035, 0.05);
      tone(330, 0.08, "triangle", 0.03, 0.1);
    },
    undo() {
      tone(494, 0.06, "sine", 0.03, 0);
      tone(392, 0.08, "sine", 0.03, 0.05);
    },
    fail() {
      tone(311, 0.14, "sine", 0.04, 0);
      tone(233, 0.22, "sine", 0.04, 0.1);
    },
    win() {
      tone(523, 0.1, "triangle", 0.045, 0);
      tone(659, 0.1, "triangle", 0.045, 0.09);
      tone(784, 0.18, "triangle", 0.045, 0.18);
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
        // 没有声音时，点击和胜负仍然生效。
      }
    },
  };
}
