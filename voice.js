(function () {
  "use strict";
  const $ = id => document.getElementById(id);
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  let recognition = null;
  let active = false;
  let speaking = false;
  let restarting = false;
  let paused = false;
  let nativeMode = false;
  let conversationMode = false;
  let activeBrowserUtterance = null;

  function show(activeNow, hint) {
    ["voicePanel", "voiceWave", "voiceActiveNote"].forEach(id => $(id)?.classList.toggle("hidden", !activeNow));
    $("micBtn")?.classList.toggle("active", activeNow);
    $("micBtn")?.setAttribute("aria-pressed", String(activeNow));
    if ($("voiceTitle")) $("voiceTitle").textContent = activeNow ? "सारथी से बातचीत चालू है" : "सारथी बंद है";
    if ($("voiceHint")) $("voiceHint").textContent = hint || "बोलना शुरू करें। जवाब आवाज़ में मिलेगा।";
  }

  function startRecognition() {
    if (!active || speaking || paused || !recognition || restarting) return;
    restarting = true;
    try { recognition.start(); } catch (_) {}
    setTimeout(() => { restarting = false; }, 350);
  }

  function stop() {
    active = false;
    speaking = false;
    paused = false;
    conversationMode = false;
    if (recognition) {
      recognition.onend = null;
      try { recognition.stop(); } catch (_) {}
      recognition = null;
    }
    activeBrowserUtterance = null;
    if (window.speechSynthesis) window.speechSynthesis.cancel();
    if (window.SarathiNative?.stopSpeaking) window.SarathiNative.stopSpeaking();
    if (nativeMode && window.SarathiNative?.endVoiceConversation) {
      window.SarathiNative.endVoiceConversation();
    } else if (nativeMode && window.SarathiNative?.stopListening) {
      window.SarathiNative.stopListening();
    }
    nativeMode = false;
    show(false);
    const status = $("status");
    if (status) status.textContent = "सारथी की बातचीत बंद कर दी गई है।";
  }

  function speak(text) {
    const answer = String(text || "").replaceAll("*", " ").replaceAll("#", " ").slice(0, 4500);
    if (!active || !answer) return;
    speaking = true;
    paused = true;
    if (nativeMode && window.SarathiNative?.speak) {
      try { window.SarathiNative.stopListening?.(); } catch (_) {}
      window.SarathiNative.speak(answer);
      return;
    }
    if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) {
      speaking = false;
      paused = false;
      const status = $("status");
      if (status) status.textContent = "इस ब्राउज़र में आवाज़ में जवाब उपलब्ध नहीं है।";
      return;
    }
    try { recognition?.stop(); } catch (_) {}
    // Invalidate the previous browser utterance before cancel(): browsers may
    // dispatch its onend/onerror asynchronously while the replacement is speaking.
    activeBrowserUtterance = null;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(answer);
    activeBrowserUtterance = utterance;
    utterance.lang = /[अ-ह]/.test(answer) ? "hi-IN" : "en-IN";
    utterance.rate = 0.96;
    const finishUtterance = () => {
      if (activeBrowserUtterance !== utterance) return;
      activeBrowserUtterance = null;
      speaking = false;
      paused = false;
      startRecognition();
    };
    utterance.onend = finishUtterance;
    utterance.onerror = finishUtterance;
    window.speechSynthesis.speak(utterance);
  }

  function start() {
    if (active) return;
    active = true;
    conversationMode = true;
    paused = false;
    if (window.SarathiNative?.startListening) {
      nativeMode = true;
      show(true, "बोलिए। सारथी सुनेगा, जवाब देगा और फिर आपकी अगली बात सुनेगा।");
      window.SarathiNative.startListening();
      return;
    }
    if (!Recognition) {
      active = false;
      conversationMode = false;
      show(false);
      const status = $("status");
      if (status) status.textContent = "माइक इस ब्राउज़र में उपलब्ध नहीं है। Chrome में माइक्रोफोन अनुमति दें।";
      return;
    }
    const engine = new Recognition();
    recognition = engine;
    engine.lang = "hi-IN";
    engine.continuous = true;
    engine.interimResults = true;
    engine.maxAlternatives = 1;
    engine.onstart = () => {
      show(true, "बोलिए। जवाब मिलने के बाद सारथी फिर सुनेगा।");
      const status = $("status");
      if (status) status.textContent = "सारथी सुन रहा है…";
    };
    engine.onresult = event => {
      let finalText = "";
      let interim = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const part = event.results[i][0]?.transcript?.trim() || "";
        if (event.results[i].isFinal) finalText += (finalText ? " " : "") + part;
        else interim += part;
      }
      if (interim && $("voiceHint")) $("voiceHint").textContent = "आप: " + interim;
      if (finalText.trim()) {
        try { engine.stop(); } catch (_) {}
        if (typeof window.sendMessage === "function") window.sendMessage(finalText.trim());
      }
    };
    engine.onerror = event => {
      if (!active) return;
      if (event.error === "not-allowed" || event.error === "service-not-allowed") {
        const status = $("status");
        if (status) status.textContent = "माइक्रोफोन अनुमति नहीं मिली। साइट सेटिंग्स में अनुमति दें।";
        stop();
      } else if (event.error !== "no-speech" && event.error !== "aborted") {
        const status = $("status");
        if (status) status.textContent = "आवाज़ पहचानने में समस्या हुई। फिर से बोलिए।";
      }
    };
    engine.onend = () => {
      if (active && !speaking && !paused) setTimeout(startRecognition, 500);
    };
    try { engine.start(); }
    catch (_) {
      active = false;
      conversationMode = false;
      recognition = null;
      show(false);
      const status = $("status");
      if (status) status.textContent = "माइक्रोफोन शुरू नहीं हुआ। अनुमति जाँचें।";
    }
  }

  window.SarathiVoice = window.SarathiVoice || {};
  window.SarathiVoice.speak = speak;
  window.SarathiVoice.isActive = () => active;
  window.SarathiVoice.isConversationMode = () => active && conversationMode;
  window.SarathiVoice.pause = () => {
    paused = true;
    try { recognition?.stop(); } catch (_) {}
    if (nativeMode) window.SarathiNative?.stopListening?.();
  };
  window.SarathiVoice.resumeAfterSpeech = () => {
    if (!active || !conversationMode) return;
    speaking = false;
    paused = false;
    if (nativeMode) {
      window.SarathiNative?.startListening?.();
    } else {
      startRecognition();
    }
  };
  window.SarathiVoice.nativeComplete = () => {
    if (conversationMode) return;
    nativeMode = false;
    active = false;
    speaking = false;
    paused = false;
    show(false);
  };

  // Android calls this callback for permission, recognition, and speech errors.
  // Keep the message visible and close the session when listening cannot continue safely.
  window.SarathiVoice.onError = message => {
    window.SarathiPlayback?.complete?.();
    const errorText = String(message || "आवाज़ सुविधा में समस्या हुई।").trim();
    const fatal = /(रद्द कर दी गई|विंडो बंद कर दी गई|माइक्रोफोन अनुमति नहीं मिली|माइक्रोफ़ोन अनुमति नहीं मिली|अनुमति नहीं मिली|कोई आवाज़ पहचान सेवा उपलब्ध नहीं|ऑफ़लाइन आवाज़ पहचान उपलब्ध नहीं|माइक्रोफ़ोन शुरू नहीं हो सका|आवाज़ पहचान विंडो नहीं खुल सकी)/i.test(errorText);
    if (fatal && active) {
      stop();
      const status = $("status");
      if (status) status.textContent = errorText;
      return;
    }
    const status = $("status");
    if (status) status.textContent = errorText;
    if ($("voiceHint")) $("voiceHint").textContent = active
      ? "आवाज़ में समस्या हुई। अनुमति और फ़ोन की आवाज़ सेवा जाँचें।"
      : errorText;
  };

  window.SarathiVoice.onSpeechComplete = () => {
    window.SarathiPlayback?.complete?.();
    window.SarathiVoice.resumeAfterSpeech();
  };
  window.SarathiVoice.stop = stop;
  window.SarathiVoice.start = start;

  document.addEventListener("DOMContentLoaded", () => {
    $("micBtn")?.addEventListener("click", () => active ? stop() : start());
    $("voiceStop")?.addEventListener("click", stop);
    document.querySelectorAll("[data-nav]").forEach(button => button.addEventListener("click", () => {
      document.querySelectorAll("[data-nav]").forEach(item => item.classList.toggle("active", item === button));
      if (button.dataset.nav === "settings") $("settingsBtn")?.click();
      if (button.dataset.nav === "chat") $("messageInput")?.focus();
      if (button.dataset.nav === "search") $("webToggle")?.click();
      if (button.dataset.nav === "home") $("chatArea")?.scrollTo({ top: 0, behavior: "smooth" });
    }));
  });
})();
