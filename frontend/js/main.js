// Điều phối chọn thuật toán, gọi API Python, hiển thị đáp án và tự động phát hoạt ảnh.

window.NT101 = window.NT101 || {};

(() => {
  const state = {
    algo: 'playfair',
    opMode: 'encrypt',
    symAlgo: 'aes',
    steps: [],
    currentStep: -1,
    isPlaying: false,
    timer: null,
    speedMs: 1450,
    lastResult: '',
    rsaSampleIdx: 0
  };

  function toggleTheme() {
    const html = document.documentElement;
    const isLight = html.getAttribute('data-theme') === 'light';
    html.setAttribute('data-theme', isLight ? 'dark' : 'light');
    document.getElementById('theme-toggle').textContent = isLight ? 'Giao diện sáng' : 'Giao diện tối';
  }

  function setRuntimeBadge(label, colorVar) {
    document.getElementById('runtime-label').textContent = label;
    document.getElementById('runtime-dot').style.backgroundColor = colorVar;
  }

  function switchStageVisibility() {
    document.getElementById('stage-playfair').classList.toggle('hidden', state.algo !== 'playfair');
    document.getElementById('stage-rsa').classList.toggle('hidden', state.algo !== 'rsa');
    document.getElementById('stage-des').classList.toggle('hidden', !(state.algo === 'symmetric' && state.symAlgo === 'des'));
    document.getElementById('stage-aes').classList.toggle('hidden', !(state.algo === 'symmetric' && state.symAlgo === 'aes'));
  }

  function initIdleDiagram() {
    if (state.algo === 'playfair') window.NT101.PlayfairAnim.initIdle();
    else if (state.algo === 'rsa') window.NT101.RsaAnim.initIdle();
    else if (state.symAlgo === 'des') window.NT101.SymmetricAnim.initDesIdle();
    else window.NT101.SymmetricAnim.initAesIdle();
  }

  function selectAlgorithm(algo) {
    stopAnimation();
    state.algo = algo;
    state.steps = [];
    state.currentStep = -1;
    state.lastResult = '';

    ['playfair', 'rsa', 'symmetric'].forEach(key => {
      const tab = document.getElementById(`btn-algo-${key}`);
      const isSelected = key === algo;
      tab.classList.toggle('active', isSelected);
      tab.setAttribute('aria-selected', String(isSelected));
      tab.setAttribute('tabindex', isSelected ? '0' : '-1');
    });

    document.getElementById('form-playfair').classList.toggle('hidden', algo !== 'playfair');
    document.getElementById('form-rsa').classList.toggle('hidden', algo !== 'rsa');
    document.getElementById('form-symmetric').classList.toggle('hidden', algo !== 'symmetric');

    switchStageVisibility();
    hideError();
    const outEl = document.getElementById('result-output');
    outEl.textContent = 'Nhấn "Chạy thuật toán" để xem kết quả và mô phỏng từng bước.';
    outEl.removeAttribute('aria-label');
    document.getElementById('result-card').classList.remove('lit');
    document.getElementById('result-meta').classList.add('hidden');
    document.getElementById('progress-bar').style.width = '0%';
    document.getElementById('progress-track')?.setAttribute('aria-valuenow', '0');
    document.getElementById('step-counter').textContent = 'Chưa có phiên mô phỏng';
    document.getElementById('step-title').textContent = 'Sẵn sàng mô phỏng';
    document.getElementById('step-desc').textContent = 'Nhập dữ liệu ở cột trái rồi nhấn "Chạy thuật toán" (hoặc Ctrl+Enter) để theo dõi từng phép biến đổi.';
    document.getElementById('step-badge').textContent = 'Chờ chạy';

    initIdleDiagram();
    updateControlsUI();
  }

  function setOperationMode(mode) {
    state.opMode = mode;
    const isEncrypt = mode === 'encrypt';
    const encBtn = document.getElementById('mode-encrypt');
    const decBtn = document.getElementById('mode-decrypt');
    encBtn.classList.toggle('active', isEncrypt);
    decBtn.classList.toggle('active', !isEncrypt);
    encBtn.setAttribute('aria-checked', String(isEncrypt));
    decBtn.setAttribute('aria-checked', String(!isEncrypt));
  }

  function setSymmetricAlgo(type) {
    state.symAlgo = type;
    const isDes = type === 'des';
    const desBtn = document.getElementById('sym-type-des');
    const aesBtn = document.getElementById('sym-type-aes');
    desBtn.classList.toggle('active', isDes);
    aesBtn.classList.toggle('active', !isDes);
    desBtn.setAttribute('aria-checked', String(isDes));
    aesBtn.setAttribute('aria-checked', String(!isDes));

    const keyLabel = document.getElementById('sym-key-label');
    const keyInput = document.getElementById('sym-key');
    const ivInput = document.getElementById('sym-iv');

    if (type === 'des') {
      keyLabel.textContent = 'Khoá bí mật DES 64-bit';
      if (keyInput.value === 'NT101-SECRET-KEY') keyInput.value = 'NT101DES';
      if (ivInput.value === '1234567890ABCDEF') ivInput.value = '12345678';
    } else {
      keyLabel.textContent = 'Khoá bí mật AES 128-bit';
      if (keyInput.value === 'NT101DES') keyInput.value = 'NT101-SECRET-KEY';
      if (ivInput.value === '12345678') ivInput.value = '1234567890ABCDEF';
    }
    switchStageVisibility();
    initIdleDiagram();
  }

  function toggleIvField() {
    const mode = document.getElementById('sym-mode').value;
    document.getElementById('sym-iv-wrap').classList.toggle('hidden', mode === 'ECB');
  }

  function randomizeRsaPrimes() {
    const samples = window.NT101.MockData.rsaSamplePrimes;
    state.rsaSampleIdx = (state.rsaSampleIdx + 1) % samples.length;
    const [p, q, e] = samples[state.rsaSampleIdx];
    document.getElementById('rsa-p').value = p;
    document.getElementById('rsa-q').value = q;
    document.getElementById('rsa-e').value = e;
  }

  function showError(msg) {
    const box = document.getElementById('error-box');
    box.textContent = msg;
    box.classList.remove('hidden');
  }

  function hideError() {
    document.getElementById('error-box').classList.add('hidden');
  }

  function copyResult() {
    if (!state.lastResult) return;
    navigator.clipboard?.writeText(state.lastResult);
    const btn = document.getElementById('copy-btn');
    btn.textContent = 'Đã chép';
    setTimeout(() => { btn.textContent = 'Sao chép'; }, 1200);
  }

  function swapResultToInput() {
    if (!state.lastResult) return;
    if (state.algo === 'playfair') document.getElementById('pf-text').value = state.lastResult;
    else if (state.algo === 'rsa') document.getElementById('rsa-text').value = state.lastResult;
    else document.getElementById('sym-text').value = state.lastResult;
    setOperationMode(state.opMode === 'encrypt' ? 'decrypt' : 'encrypt');
    runAlgorithm();
  }

  function collectPayload() {
    if (state.algo === 'playfair') {
      return {
        algorithm: 'playfair',
        mode: state.opMode,
        payload: {
          key: document.getElementById('pf-key').value,
          text: document.getElementById('pf-text').value
        }
      };
    }
    if (state.algo === 'rsa') {
      return {
        algorithm: 'rsa',
        mode: state.opMode,
        payload: {
          p: document.getElementById('rsa-p').value,
          q: document.getElementById('rsa-q').value,
          e: document.getElementById('rsa-e').value,
          text: document.getElementById('rsa-text').value
        }
      };
    }
    return {
      algorithm: state.symAlgo,
      mode: state.opMode,
      payload: {
        cipher_mode: document.getElementById('sym-mode').value,
        key: document.getElementById('sym-key').value,
        iv: document.getElementById('sym-iv').value,
        text: document.getElementById('sym-text').value
      }
    };
  }

  async function executeViaBackendOrLocal(req) {
    if (window.location.protocol.startsWith('http')) {
      try {
        const res = await fetch('/api/run', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(req)
        });
        const data = await res.json();
        if (res.ok && data.status === 'ok') {
          setRuntimeBadge('Python Backend', 'var(--success)');
          const meta = Object.entries(data.metadata || {}).map(([label, value]) => ({ label, value: String(value) }));
          return { result: data.result, meta, steps: data.steps || [] };
        }
        if (data.status === 'error') {
          throw new Error(data.message || 'Lỗi từ thuật toán Python.');
        }
      } catch (err) {
        if (err && err.name !== 'TypeError' && !String(err.message).includes('fetch')) {
          throw err;
        }
      }
    }

    setRuntimeBadge('Mô phỏng cục bộ', 'var(--primary)');
    if (req.algorithm === 'playfair') return window.NT101.PlayfairAnim.executeLocal(req.mode, req.payload);
    if (req.algorithm === 'rsa') return window.NT101.RsaAnim.executeLocal(req.mode, req.payload);
    return window.NT101.SymmetricAnim.executeLocal(req.algorithm, req.mode, req.payload);
  }

  async function runAlgorithm() {
    hideError();
    stopAnimation();
    switchStageVisibility();
    initIdleDiagram();
    document.getElementById('result-card').classList.remove('lit');

    try {
      const req = collectPayload();
      const output = await executeViaBackendOrLocal(req);

      state.lastResult = output.result;
      state.steps = output.steps || [];
      state.currentStep = 0;

      revealOutputWithDecode(output.result);
      renderMetaCards(output.meta || []);

      if (state.steps.length > 0) {
        renderCurrentStep();
        startAutoPlay();
      } else {
        document.getElementById('result-card').classList.add('lit');
      }
    } catch (err) {
      showError(err.message || 'Dữ liệu đầu vào không hợp lệ.');
    }
  }

  function renderMetaCards(items) {
    const container = document.getElementById('result-meta');
    if (!items.length) {
      container.classList.add('hidden');
      return;
    }
    container.classList.remove('hidden');
    container.innerHTML = items.map(item => `
      <div class="meta-item">
        <div class="meta-label">${item.label}</div>
        <div class="mono meta-val">${item.value}</div>
      </div>
    `).join('');
  }

  function startAutoPlay() {
    if (!state.steps.length) return;
    state.isPlaying = true;
    updateControlsUI();
    clearInterval(state.timer);
    state.timer = setInterval(() => {
      if (state.currentStep < state.steps.length - 1) {
        state.currentStep++;
        renderCurrentStep();
      } else {
        stopAnimation();
      }
    }, state.speedMs);
  }

  function stopAnimation() {
    state.isPlaying = false;
    clearInterval(state.timer);
    state.timer = null;
    updateControlsUI();
  }

  function togglePlay() {
    if (!state.steps.length) return;
    if (state.isPlaying) {
      stopAnimation();
    } else {
      if (state.currentStep >= state.steps.length - 1) {
        state.currentStep = 0;
        renderCurrentStep();
      }
      startAutoPlay();
    }
  }

  function prevStep() {
    if (!state.steps.length) return;
    stopAnimation();
    if (state.currentStep > 0) {
      state.currentStep--;
      renderCurrentStep();
    }
  }

  function nextStep() {
    if (!state.steps.length) return;
    stopAnimation();
    if (state.currentStep < state.steps.length - 1) {
      state.currentStep++;
      renderCurrentStep();
    }
  }

  function replayAnimation() {
    if (!state.steps.length) return;
    stopAnimation();
    state.currentStep = 0;
    renderCurrentStep();
    startAutoPlay();
  }

  function changeSpeed() {
    state.speedMs = Number(document.getElementById('ctrl-speed').value);
    if (state.isPlaying) startAutoPlay();
  }

  let decodeRaf = null;

  function revealOutputWithDecode(finalText) {
    const outEl = document.getElementById('result-output');
    if (decodeRaf) cancelAnimationFrame(decodeRaf);
    outEl.setAttribute('aria-label', finalText);

    const reducedMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    if (reducedMotion || !finalText || finalText.length > 96) {
      outEl.textContent = finalText;
      return;
    }

    const charset = 'ABCDEF0123456789XYZ';
    const duration = 180;
    const start = performance.now();

    function frame(now) {
      const progress = Math.min(1, (now - start) / duration);
      const locked = Math.floor(progress * finalText.length);
      let rendered = finalText.slice(0, locked);
      for (let i = locked; i < finalText.length; i++) {
        const ch = finalText[i];
        rendered += ch === ' ' ? ' ' : charset[(i + Math.floor(now / 28)) % charset.length];
      }
      outEl.textContent = rendered;
      if (progress < 1) {
        decodeRaf = requestAnimationFrame(frame);
      } else {
        outEl.textContent = finalText;
        decodeRaf = null;
      }
    }

    decodeRaf = requestAnimationFrame(frame);
  }

  function jumpToStep(index) {
    if (!state.steps.length) return;
    stopAnimation();
    state.currentStep = Math.max(0, Math.min(state.steps.length - 1, index));
    renderCurrentStep();
  }

  function updateControlsUI() {
    const hasSteps = state.steps.length > 0;
    document.getElementById('ctrl-prev').disabled = !hasSteps || state.currentStep <= 0;
    document.getElementById('ctrl-next').disabled = !hasSteps || state.currentStep >= state.steps.length - 1;
    document.getElementById('ctrl-play').disabled = !hasSteps;
    document.getElementById('ctrl-replay').disabled = !hasSteps;
    document.getElementById('ctrl-play').textContent = state.isPlaying ? 'Tạm dừng' : 'Phát tiếp';
  }

  function renderCurrentStep() {
    const step = state.steps[state.currentStep];
    if (!step) return;
    const total = state.steps.length;
    const isLast = state.currentStep === total - 1;
    const pct = Math.round(((state.currentStep + 1) / total) * 100);

    document.getElementById('progress-bar').style.width = `${pct}%`;
    document.getElementById('progress-track')?.setAttribute('aria-valuenow', String(pct));
    document.getElementById('step-counter').textContent = `Bước ${state.currentStep + 1} / ${total}`;
    document.getElementById('step-title').textContent = step.title || '';
    document.getElementById('step-desc').textContent = step.description || '';
    document.getElementById('step-badge').textContent = step.badge || `Bước ${state.currentStep + 1}`;

    document.getElementById('result-card').classList.toggle('lit', isLast);

    if (state.algo === 'playfair') window.NT101.PlayfairAnim.renderStep(step);
    else if (state.algo === 'rsa') window.NT101.RsaAnim.renderStep(step);
    else if (state.symAlgo === 'des') window.NT101.SymmetricAnim.renderDesStep(step);
    else window.NT101.SymmetricAnim.renderAesStep(step);

    updateControlsUI();
  }

  function bindInteractiveControls() {
    const track = document.getElementById('progress-track');
    if (track) {
      track.addEventListener('click', (event) => {
        if (!state.steps.length) return;
        const rect = track.getBoundingClientRect();
        const ratio = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width));
        const targetIndex = Math.round(ratio * (state.steps.length - 1));
        jumpToStep(targetIndex);
      });
    }

    const tabOrder = ['playfair', 'rsa', 'symmetric'];
    tabOrder.forEach((key, idx) => {
      const tab = document.getElementById(`btn-algo-${key}`);
      if (!tab) return;
      tab.addEventListener('keydown', (event) => {
        let nextIdx = -1;
        if (event.key === 'ArrowRight') nextIdx = (idx + 1) % tabOrder.length;
        else if (event.key === 'ArrowLeft') nextIdx = (idx - 1 + tabOrder.length) % tabOrder.length;
        else if (event.key === 'Home') nextIdx = 0;
        else if (event.key === 'End') nextIdx = tabOrder.length - 1;

        if (nextIdx >= 0) {
          event.preventDefault();
          const nextAlgo = tabOrder[nextIdx];
          selectAlgorithm(nextAlgo);
          document.getElementById(`btn-algo-${nextAlgo}`)?.focus();
        }
      });
    });

    document.addEventListener('keydown', (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
        event.preventDefault();
        runAlgorithm();
        return;
      }

      const tag = (document.activeElement?.tagName || '').toLowerCase();
      if (tag === 'input' || tag === 'textarea' || tag === 'select' || !state.steps.length) return;

      if (event.key === 'ArrowLeft') {
        event.preventDefault();
        prevStep();
      } else if (event.key === 'ArrowRight') {
        event.preventDefault();
        nextStep();
      } else if (event.key === ' ' && tag !== 'button') {
        event.preventDefault();
        togglePlay();
      }
    });
  }

  Object.assign(window.NT101, {
    toggleTheme,
    selectAlgorithm,
    setOperationMode,
    setSymmetricAlgo,
    toggleIvField,
    randomizeRsaPrimes,
    copyResult,
    swapResultToInput,
    runAlgorithm,
    togglePlay,
    prevStep,
    nextStep,
    replayAnimation,
    changeSpeed,
    jumpToStep
  });

  document.addEventListener('DOMContentLoaded', () => {
    setOperationMode('encrypt');
    setSymmetricAlgo('aes');
    selectAlgorithm('playfair');
    bindInteractiveControls();
  });
})();
