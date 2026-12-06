package com.sarathi.ai;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebChromeClient;
import android.webkit.JsResult;
import android.webkit.JsPromptResult;
import android.widget.EditText;
import android.text.InputType;
import android.webkit.ValueCallback;
import android.webkit.WebResourceRequest;


import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Locale;
import java.util.Set;

public class MainActivity extends Activity {
    private static final int REQUEST_RECORD_AUDIO = 1201;
    private static final int REQUEST_SPEECH_ACTIVITY = 1204;
    private boolean speechActivityFallbackLaunched = false;
    // Online speech permission is remembered only for the current user-started voice session.
    private boolean voiceSessionOnlineConsent = false;
    private boolean voiceConversationActive = false;
    private boolean voiceRequestInProgress = false;
    // Pause foreground recognition when Sarathi is covered; resume only after Sarathi returns.
    private boolean nativeListeningPausedForAppPause = false;
    // True only between Activity onResume/onPause; bridge callbacks may arrive asynchronously.
    private boolean activityResumed = false;
    private int voiceRecognitionRetryAttempt = 0;
    private Runnable voiceRecognitionRetry;
    private static final String APP_HOST = "mjmanjumanjeet0-svg.github.io";
    private WebView webView;
    private boolean nativeBridgeAttached = true;
    private boolean nativeBridgeReloadPending = false;
    private ValueCallback<Uri[]> filePathCallback;
    private static final int REQUEST_FILE_CHOOSER = 1202;
    private SpeechRecognizer speechRecognizer;
    private TextToSpeech textToSpeech;
    private boolean ttsReady = false;
    private String pendingSpeechText = null;
    private long speechUtteranceSequence = 0;
    private String activeSpeechUtteranceId = null;
    private Voice localHindiVoice;
    private Voice localEnglishVoice;
    private boolean pendingListen = false;
    private boolean nativeStopRequested = false;
    private String selectedSpeechLanguage = "hi-IN";
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        webView = new WebView(this);
        setContentView(webView);
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        // The app shell is hosted on GitHub Pages; avoid stale cached JavaScript
        // after web fixes are published.
        settings.setCacheMode(WebSettings.LOAD_NO_CACHE);
        settings.setLoadsImagesAutomatically(true);
        settings.setMediaPlaybackRequiresUserGesture(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        settings.setSupportMultipleWindows(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            settings.setSafeBrowsingEnabled(true);
        }

        textToSpeech = new TextToSpeech(this, status -> {
            if (status == TextToSpeech.SUCCESS && textToSpeech != null) {
                ttsReady = true;
                try {
                    Set<Voice> voices = textToSpeech.getVoices();
                    if (voices != null) {
                        for (Voice voice : voices) {
                            Locale locale = voice.getLocale();
                            if (locale == null || voice.isNetworkConnectionRequired()) continue;
                            if ("hi".equalsIgnoreCase(locale.getLanguage())
                                    && ("IN".equalsIgnoreCase(locale.getCountry()) || locale.getCountry().isEmpty())
                                    && (localHindiVoice == null || voice.getQuality() > localHindiVoice.getQuality())) {
                                localHindiVoice = voice;
                            } else if ("en".equalsIgnoreCase(locale.getLanguage())
                                    && ("IN".equalsIgnoreCase(locale.getCountry()) || "US".equalsIgnoreCase(locale.getCountry())
                                    || locale.getCountry().isEmpty())
                                    && (localEnglishVoice == null || voice.getQuality() > localEnglishVoice.getQuality())) {
                                localEnglishVoice = voice;
                            }
                        }
                        if (localHindiVoice != null) textToSpeech.setVoice(localHindiVoice);
                    }
                } catch (Exception ignored) {
                    localHindiVoice = null;
                    localEnglishVoice = null;
                }
                if (pendingSpeechText != null && !pendingSpeechText.trim().isEmpty()) {
                    String queuedText = pendingSpeechText;
                    pendingSpeechText = null;
                    new SarathiBridge().speak(queuedText);
                }
            } else {
                ttsReady = false;
                notifyVoice("onError", "फ़ोन की Text-to-Speech सेवा शुरू नहीं हो सकी। Android में टेक्स्ट-टू-स्पीच इंजन जाँचें।");
            }
        });

        webView.addJavascriptInterface(new SarathiBridge(), "SarathiNative");
        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onJsPrompt(WebView view, String url, String message,
                    String defaultValue, JsPromptResult result) {
                Uri pageUri = Uri.parse(url == null ? "" : url);
                if (!isTrustedAppUrl(pageUri)) {
                    result.cancel();
                    return true;
                }
                EditText passwordInput = new EditText(MainActivity.this);
                passwordInput.setSingleLine(true);
                passwordInput.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
                passwordInput.setHint("लॉगिन पासवर्ड");
                new android.app.AlertDialog.Builder(MainActivity.this)
                        .setTitle("सारथी AI लॉगिन")
                        .setMessage(message == null ? "अपना लॉगिन पासवर्ड लिखें:" : message)
                        .setView(passwordInput)
                        .setPositiveButton("लॉगिन", (dialog, which) ->
                                result.confirm(passwordInput.getText().toString()))
                        .setNegativeButton("रद्द करें", (dialog, which) -> result.cancel())
                        .setOnCancelListener(dialog -> result.cancel())
                        .show();
                return true;
            }

            @Override
            public boolean onJsConfirm(WebView view, String url, String message, JsResult result) {
                if (!isTrustedAppUrl(Uri.parse(url == null ? "" : url))) {
                    result.cancel();
                    return true;
                }
                new android.app.AlertDialog.Builder(MainActivity.this)
                        .setTitle("सारथी AI की अनुमति")
                        .setMessage(message == null ? "क्या यह कार्रवाई करनी है?" : message)
                        .setPositiveButton("हाँ, आगे बढ़ें", (dialog, which) -> result.confirm())
                        .setNegativeButton("रद्द करें", (dialog, which) -> result.cancel())
                        .setOnCancelListener(dialog -> result.cancel())
                        .show();
                return true;
            }

            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback,
                    FileChooserParams params) {
                if (filePathCallback != null) filePathCallback.onReceiveValue(null);
                filePathCallback = callback;
                try {
                    Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                    intent.addCategory(Intent.CATEGORY_OPENABLE);
                    intent.setType("*/*");
                    if (params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE) {
                        intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                    }
                    startActivityForResult(intent, REQUEST_FILE_CHOOSER);
                    return true;
                } catch (Exception error) {
                    filePathCallback = null;
                    callback.onReceiveValue(null);
                    notifyVoice("onError", "फ़ाइल चुनने की विंडो नहीं खुली। फ़ाइल की सामग्री अपने-आप कहीं नहीं भेजी गई।");
                    return false;
                }
            }
        });

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public void onPageStarted(WebView view, String url, android.graphics.Bitmap favicon) {
                Uri uri = Uri.parse(url == null ? "" : url);
                if (isTrustedAppUrl(uri)) {
                    if (!nativeBridgeAttached) {
                        view.addJavascriptInterface(new SarathiBridge(), "SarathiNative");
                        nativeBridgeAttached = true;
                        nativeBridgeReloadPending = true;
                    }
                    super.onPageStarted(view, url, favicon);
                    return;
                }

                String scheme = uri.getScheme();
                if ("https".equalsIgnoreCase(scheme) || "http".equalsIgnoreCase(scheme)) {
                    if (nativeBridgeAttached) {
                        view.removeJavascriptInterface("SarathiNative");
                        nativeBridgeAttached = false;
                    }
                    super.onPageStarted(view, url, favicon);
                    return;
                }
                view.stopLoading();
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                super.onPageFinished(view, url);
                if (isTrustedAppUrl(Uri.parse(url == null ? "" : url)) && nativeBridgeReloadPending) {
                    nativeBridgeReloadPending = false;
                    view.reload();
                }
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri target = request.getUrl();
                if (isTrustedAppUrl(target)) {
                    if (!nativeBridgeAttached) {
                        view.addJavascriptInterface(new SarathiBridge(), "SarathiNative");
                        nativeBridgeAttached = true;
                        nativeBridgeReloadPending = false;
                    }
                    return false;
                }

                String scheme = target == null ? null : target.getScheme();
                if ("https".equalsIgnoreCase(scheme) && target.getHost() != null
                        && target.getUserInfo() == null) {
                    if (nativeBridgeAttached) {
                        view.removeJavascriptInterface("SarathiNative");
                        nativeBridgeAttached = false;
                    }
                    nativeBridgeReloadPending = false;
                    // Open publisher links in the device browser so users can
                    // read the full article and return to Sarathi without
                    // navigating the app's WebView away from the chat.
                    try {
                        Intent browserIntent = new Intent(Intent.ACTION_VIEW, target);
                        startActivity(browserIntent);
                    } catch (android.content.ActivityNotFoundException ignored) {
                        // Keep the chat open if no browser is installed.
                    }
                    return true;
                }
                return true;
            }
        });

        webView.loadUrl("https://" + APP_HOST + "/sarathi-ai/");
    }

    // The JavaScript bridge is privileged: trust only the exact Sarathi Pages
    // origin and app entry paths, never a sibling path, custom port, or user-info URL.
    private boolean isTrustedAppUrl(Uri uri) {
        if (uri == null
                || !"https".equalsIgnoreCase(uri.getScheme())
                || !APP_HOST.equalsIgnoreCase(uri.getHost())
                || (uri.getPort() != -1 && uri.getPort() != 443)
                || uri.getUserInfo() != null) {
            return false;
        }
        String path = uri.getPath();
        return "/sarathi-ai".equals(path)
                || "/sarathi-ai/".equals(path)
                || "/sarathi-ai/index.html".equals(path);
    }

    private void notifyVoice(String callback, String message) {
        if (webView == null) return;
        String safeMessage = JSONObject.quote(message == null ? "" : message);
        mainHandler.post(() -> {
            if (webView != null) {
                webView.evaluateJavascript(
                    "window.SarathiVoice && window.SarathiVoice." + callback + "(" + safeMessage + ");",
                    null
                );
            }
        });
    }

    private void startListening() {
        // JavaScript bridge callbacks must not reactivate microphone capture in the background.
        if (!activityResumed || isFinishing() || isDestroyed()) return;
        nativeListeningPausedForAppPause = false;
        voiceRequestInProgress = false;
        voiceConversationActive = true;
        voiceRecognitionRetryAttempt = 0;
        if (voiceRecognitionRetry != null) mainHandler.removeCallbacks(voiceRecognitionRetry);
        voiceRecognitionRetry = null;
        // After the user has explicitly approved online recognition once in this
        // voice conversation, reuse that choice for subsequent turns without
        // showing the consent dialog after every spoken question.
        if (voiceSessionOnlineConsent) {
            startRecognition(true);
            return;
        }
        if (Build.VERSION.SDK_INT >= 34) {
            selectedSpeechLanguage = "auto";
            beginListeningWithSelectedLanguage();
            return;
        }
        selectedSpeechLanguage = "hi-IN";
        beginListeningWithSelectedLanguage();
    }

    private void beginListeningWithSelectedLanguage() {
        if (!voiceConversationActive || !activityResumed || nativeListeningPausedForAppPause || isFinishing() || isDestroyed()) return;
        if (!hasMicrophonePermission()) {
            pendingListen = true;
            requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, REQUEST_RECORD_AUDIO);
            return;
        }

        boolean offlineAvailable = Build.VERSION.SDK_INT >= Build.VERSION_CODES.S
                && SpeechRecognizer.isOnDeviceRecognitionAvailable(this);
        if (offlineAvailable) {
            startRecognition(false);
            return;
        }

        // Never send microphone audio to an online recognition service without a clear, per-use choice.
        showOnlineVoiceConsent("इस फ़ोन पर चुनी हुई भाषा की ऑफ़लाइन आवाज़ पहचान उपलब्ध नहीं है। अगर आप आगे बढ़ते हैं, तो आपकी आवाज़ पहचानने के लिए इंटरनेट के ज़रिए फ़ोन की स्पीच सेवा को भेजी जा सकती है। क्या आप इस बार ऑनलाइन पहचान इस्तेमाल करना चाहते हैं?");
    }

    private void showOnlineVoiceConsent(String message) {
        if (!voiceConversationActive || !activityResumed || nativeListeningPausedForAppPause || isFinishing() || isDestroyed()) return;
        new android.app.AlertDialog.Builder(this)
                .setTitle("आवाज़ पहचान")
                .setMessage(message)
                .setPositiveButton("हाँ, इस बातचीत में इस्तेमाल करें", (dialog, which) -> {
                    voiceSessionOnlineConsent = true;
                    startRecognition(true);
                })
                .setNegativeButton("रद्द करें", (dialog, which) -> {
                    notifyVoice("onError", "ऑनलाइन आवाज़ पहचान रद्द कर दी गई। आपकी आवाज़ नहीं सुनी गई।");
                })
                .setOnCancelListener(dialog ->
                    notifyVoice("onError", "आवाज़ पहचान की अनुमति विंडो बंद कर दी गई। बातचीत बंद है।")
                )
                .setCancelable(true)
                .show();
    }

    private String getSpeechErrorMessage(int error, boolean online) {
        switch (error) {
            case SpeechRecognizer.ERROR_NETWORK:
            case SpeechRecognizer.ERROR_NETWORK_TIMEOUT:
                return "आवाज़ पहचान सेवा तक नेटवर्क नहीं पहुँच रहा। मोबाइल डेटा चालू करके फिर कोशिश करें। (त्रुटि " + error + ")";
            case SpeechRecognizer.ERROR_SERVER:
            case SpeechRecognizer.ERROR_SERVER_DISCONNECTED:
                return "Google/फ़ोन की आवाज़ पहचान सेवा ने जवाब नहीं दिया। Google ऐप और Speech Services को अपडेट करें। (त्रुटि " + error + ")";
            case SpeechRecognizer.ERROR_CLIENT:
                return "फ़ोन की स्पीच सेवा शुरू नहीं हो सकी। डिफ़ॉल्ट डिजिटल असिस्टेंट/स्पीच सेवा जाँचें। (त्रुटि " + error + ")";
            case SpeechRecognizer.ERROR_NO_MATCH:
            case SpeechRecognizer.ERROR_SPEECH_TIMEOUT:
                return "आवाज़ साफ़ नहीं मिली। माइक्रोफ़ोन के पास धीरे और स्पष्ट बोलकर फिर कोशिश करें। (त्रुटि " + error + ")";
            case SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED:
            case SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE:
                return "फ़ोन की स्पीच सेवा में हिंदी (भारत) उपलब्ध नहीं है। Google ऐप या Speech Services में हिंदी भाषा जोड़ें। (त्रुटि " + error + ")";
            case SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS:
                return "माइक्रोफ़ोन अनुमति नहीं मिली। फ़ोन की ऐप सेटिंग में अनुमति दें।";
            case SpeechRecognizer.ERROR_RECOGNIZER_BUSY:
                return "आवाज़ पहचान पहले से चल रही है। कुछ सेकंड बाद फिर कोशिश करें। (त्रुटि " + error + ")";
            default:
                return (online ? "ऑनलाइन" : "ऑफ़लाइन") + " आवाज़ पहचान विफल हुई। Google ऐप/Speech Services, हिंदी भाषा और नेटवर्क जाँचें। (त्रुटि " + error + ")";
        }
    }

    private void launchSystemSpeechActivity() {
        if (!voiceConversationActive || !activityResumed || nativeListeningPausedForAppPause || isFinishing() || isDestroyed()) return;
        speechActivityFallbackLaunched = true;
        SpeechRecognizer current = speechRecognizer;
        speechRecognizer = null;
        if (current != null) {
            try { current.cancel(); } catch (Exception ignored) {}
            try { current.destroy(); } catch (Exception ignored) {}
        }
        try {
            Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE,
                    "auto".equals(selectedSpeechLanguage) ? "hi-IN" : selectedSpeechLanguage);
            intent.putExtra(RecognizerIntent.EXTRA_PROMPT, "सारथी के लिए बोलिए");
            intent.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, false);
            intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 3);
            startActivityForResult(intent, REQUEST_SPEECH_ACTIVITY);
        } catch (Exception error) {
            speechActivityFallbackLaunched = false;
            notifyVoice("onError", "फ़ोन की आवाज़ पहचान विंडो नहीं खुल सकी। Google ऐप या Speech Services की अनुमति जाँचें।");
            }
    }

    // Pause only the current recognition request while Sarathi prepares a reply.
    // Keep the voice session and its consent alive for the next conversational turn.
    private void pauseNativeListeningForReply() {
        nativeStopRequested = true;
        SpeechRecognizer current = speechRecognizer;
        speechRecognizer = null;
        if (current != null) {
            try { current.cancel(); } catch (Exception ignored) {}
            try { current.destroy(); } catch (Exception ignored) {}
        }
    }

    private void stopNativeListening() {
        nativeListeningPausedForAppPause = false;
        voiceConversationActive = false;
        voiceSessionOnlineConsent = false;
        voiceRecognitionRetryAttempt = 0;
        if (voiceRecognitionRetry != null) mainHandler.removeCallbacks(voiceRecognitionRetry);
        voiceRecognitionRetry = null;
        nativeStopRequested = true;
        SpeechRecognizer current = speechRecognizer;
        speechRecognizer = null;
        if (current != null) {
            try { current.cancel(); } catch (Exception ignored) {}
            try { current.destroy(); } catch (Exception ignored) {}
        }
}

    private void scheduleVoiceRecognitionRetry(boolean online) {
        // A delayed retry must never restart microphone capture while the Activity is backgrounded.
        if (!voiceConversationActive || !activityResumed || nativeListeningPausedForAppPause || isFinishing() || isDestroyed()) return;
        if (voiceRecognitionRetry != null) mainHandler.removeCallbacks(voiceRecognitionRetry);
        voiceRecognitionRetryAttempt = Math.min(voiceRecognitionRetryAttempt + 1, 6);
        long delayMs = Math.min(900L * voiceRecognitionRetryAttempt, 5000L);
        notifyVoice("onStatus", "सारथी सुन रहा है। आवाज़ साफ़ नहीं मिली तो अपने-आप फिर कोशिश करेगा…");
        voiceRecognitionRetry = () -> {
            voiceRecognitionRetry = null;
            if (!voiceConversationActive || !activityResumed || nativeListeningPausedForAppPause || isFinishing() || isDestroyed()) return;
            startRecognition(online);
        };
        mainHandler.postDelayed(voiceRecognitionRetry, delayMs);
    }

    private boolean hasMicrophonePermission() {
        return Build.VERSION.SDK_INT < 23
                || checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED;
    }

    private void startRecognition(boolean useOnlineService) {
        // All recognition entry points, including callbacks and retries, share this foreground guard.
        if (!voiceConversationActive || !activityResumed || nativeListeningPausedForAppPause || isFinishing() || isDestroyed()) return;
        nativeStopRequested = false;
        try {
            // Re-check permission immediately before starting the speech service.
            if (!hasMicrophonePermission()) {
                pendingListen = true;
                requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, REQUEST_RECORD_AUDIO);
                return;
            }
            if (!SpeechRecognizer.isRecognitionAvailable(this)) {
                if (voiceConversationActive && useOnlineService) {
                    notifyVoice("onStatus", "फ़ोन की आवाज़ सेवा अभी उपलब्ध नहीं है। सारथी फिर कोशिश करेगा…");
                    scheduleVoiceRecognitionRetry(true);
                } else {
                    notifyVoice("onError", "इस फ़ोन में कोई आवाज़ पहचान सेवा उपलब्ध नहीं मिली। Google ऐप या Speech Services इंस्टॉल/अपडेट करें और फिर कोशिश करें।");
                    }
                return;
            }
            if (speechRecognizer != null) {
                speechRecognizer.cancel();
                speechRecognizer.destroy();
                speechRecognizer = null;
            }

            if (useOnlineService) {
                speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this);
            } else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S
                    && SpeechRecognizer.isOnDeviceRecognitionAvailable(this)) {
                speechRecognizer = SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
            } else {
                notifyVoice("onError", "ऑफ़लाइन आवाज़ पहचान उपलब्ध नहीं है।");
                return;
            }

            final SpeechRecognizer recognizerForSession = speechRecognizer;
            recognizerForSession.setRecognitionListener(new RecognitionListener() {
                private boolean isCurrentRecognizer() {
                    return speechRecognizer == recognizerForSession && !nativeStopRequested;
                }
                @Override public void onReadyForSpeech(Bundle params) {
                    if (!isCurrentRecognizer()) return;
                    String languageLabel = "en-IN".equals(selectedSpeechLanguage)
                            ? "English" : ("auto".equals(selectedSpeechLanguage) ? "हिन्दी + English" : "हिन्दी");
                    notifyVoice("onStatus", useOnlineService
                            ? "बोलिए, ऑनलाइन " + languageLabel + " आवाज़ पहचान चालू है…"
                            : "बोलिए, ऑफ़लाइन " + languageLabel + " आवाज़ पहचान चालू है…");
                }
                @Override public void onBeginningOfSpeech() {}
                @Override public void onRmsChanged(float rmsdB) {}
                @Override public void onBufferReceived(byte[] buffer) {}
                @Override public void onEndOfSpeech() {
                    if (!isCurrentRecognizer()) return;
                    notifyVoice("onStatus", "आवाज़ समझी जा रही है…");
                }
                @Override public void onError(int error) {
                    if (!isCurrentRecognizer()) return;
                    if (nativeStopRequested) {
                        nativeStopRequested = false;
                        return;
                    }
                    if (error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS
                            && !hasMicrophonePermission()) {
                        pendingListen = false;
                        notifyVoice("onError", "Android ने माइक्रोफ़ोन अनुमति नहीं दी। सेटिंग में Sarathi AI → माइक्रोफ़ोन → केवल ऐप इस्तेमाल करते समय अनुमति चुनें।");
                        } else if (!useOnlineService
                            && (error == SpeechRecognizer.ERROR_NO_MATCH
                                || error == SpeechRecognizer.ERROR_SPEECH_TIMEOUT)
                            && voiceConversationActive) {
                        // Silence or an unclear phrase is not a reason to switch
                        // recognition providers or ask for online consent.
                        notifyVoice("onStatus", "आवाज़ साफ़ नहीं मिली। सारथी फिर सुन रहा है…");
                        scheduleVoiceRecognitionRetry(false);
                    } else if (!useOnlineService) {
                        // If the offline provider fails (including provider-side error 9),
                        // offer the normal recognizer only after explicit per-use consent.
                        mainHandler.post(() -> showOnlineVoiceConsent(
                                error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS
                                        ? "Sarathi AI को माइक्रोफ़ोन अनुमति मिली है, लेकिन फ़ोन की ऑफ़लाइन स्पीच सेवा ने अनुमति त्रुटि (कोड 9) दी। क्या आप इस बार इंटरनेट के माध्यम से आवाज़ पहचान इस्तेमाल करना चाहते हैं?"
                                        : "इस फ़ोन की ऑफ़लाइन हिंदी आवाज़ पहचान अभी काम नहीं कर पाई। क्या आप इस बार इंटरनेट के माध्यम से आवाज़ पहचान इस्तेमाल करना चाहते हैं?"
                        ));
                    } else if (voiceConversationActive && useOnlineService
                            && error != SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS) {
                        // No-match, silence, network hiccups and provider restarts must
                        // never terminate an active hands-free conversation.
                        notifyVoice("onStatus", error == SpeechRecognizer.ERROR_NO_MATCH
                                || error == SpeechRecognizer.ERROR_SPEECH_TIMEOUT
                                ? "आवाज़ साफ़ नहीं मिली। सारथी फिर सुन रहा है…"
                                : "आवाज़ सेवा में थोड़ी रुकावट आई। सारथी फिर सुन रहा है…");
                        scheduleVoiceRecognitionRetry(true);
                    } else if (error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS
                            && useOnlineService && !speechActivityFallbackLaunched) {
                        // Some Android speech providers reject direct app-bound recognition
                        // with error 9 even when RECORD_AUDIO is granted. Fall back to the
                        // system recognition UI, which delegates capture to the provider's
                        // own activity. This path is reached only after per-use online consent.
                        launchSystemSpeechActivity();
                    } else if (error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS) {
                        notifyVoice("onError", "Android की स्पीच सेवा ने अनुमति त्रुटि (कोड 9) दी। सारथी की ऐप अनुमति चालू है, फिर भी फ़ोन की पहचान सेवा ने सीधे सुनने की अनुमति नहीं दी।");
                        } else {
                        notifyVoice("onError", getSpeechErrorMessage(error, true));
                        }
                    if (speechRecognizer == recognizerForSession) {
                        recognizerForSession.destroy();
                        speechRecognizer = null;
                    }
                }
                @Override public void onResults(Bundle results) {
                    if (!isCurrentRecognizer()) return;
                    if (nativeStopRequested) {
                        nativeStopRequested = false;
                        return;
                    }
                    ArrayList<String> matches = results == null ? null
                        : results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                    if (matches != null && !matches.isEmpty()) {
                        notifyVoice("onResult", matches.get(0));
                    } else if (voiceConversationActive && useOnlineService) {
                        notifyVoice("onStatus", "आवाज़ साफ़ नहीं मिली। सारथी फिर सुन रहा है…");
                        scheduleVoiceRecognitionRetry(true);
                    } else {
                        notifyVoice("onError", "आवाज़ से शब्द समझ नहीं आए। फिर बोलकर देखें।");
                    }
                    if (voiceConversationActive && useOnlineService) {
                        // Keep the active foreground voice session ready for its next turn.
                        if (matches != null && !matches.isEmpty()) voiceRecognitionRetryAttempt = 0;
                    } else {
                        voiceRecognitionRetryAttempt = 0;
                        }
                    if (speechRecognizer == recognizerForSession) {
                        recognizerForSession.destroy();
                        speechRecognizer = null;
                    }
                }
                @Override public void onPartialResults(Bundle partialResults) {
                    if (!isCurrentRecognizer()) return;
                }
                @Override public void onEvent(int eventType, Bundle params) {}
            });

            Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE,
                    "auto".equals(selectedSpeechLanguage) ? "hi-IN" : selectedSpeechLanguage);
            // Android 14+ providers may detect Hindi and English automatically.
            if (Build.VERSION.SDK_INT >= 34 && "auto".equals(selectedSpeechLanguage)) {
                intent.putExtra(RecognizerIntent.EXTRA_ENABLE_LANGUAGE_DETECTION, true);
                intent.putExtra(
                    RecognizerIntent.EXTRA_LANGUAGE_DETECTION_ALLOWED_LANGUAGES,
                    new String[]{"hi-IN", "en-IN"}
                );
            }
            intent.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, !useOnlineService);
            intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false);
            speechRecognizer.startListening(intent);
        } catch (Exception error) {
            if (voiceConversationActive && useOnlineService) {
                notifyVoice("onStatus", "माइक्रोफ़ोन फिर से शुरू किया जा रहा है…");
                scheduleVoiceRecognitionRetry(true);
            } else {
                notifyVoice("onError", "माइक्रोफ़ोन शुरू नहीं हो सका।");
                }
        }
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == REQUEST_RECORD_AUDIO) {
            boolean granted = grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED;
            if (granted && pendingListen) {
                pendingListen = false;
                beginListeningWithSelectedLanguage();
            } else {
                pendingListen = false;
                notifyVoice("onError", "माइक्रोफ़ोन अनुमति नहीं मिली। अनुमति के बिना आवाज़ नहीं सुनी जाएगी।");
            }
        }
    }

    private class SarathiBridge {
        @JavascriptInterface
        public void startListening() {
            runOnUiThread(() -> {
                MainActivity.this.startListening();
            });
        }

        @JavascriptInterface
        public void setVoiceRequestInProgress(boolean inProgress) {
            runOnUiThread(() -> voiceRequestInProgress = inProgress);
        }

        @JavascriptInterface
        public void stopListening() {
            runOnUiThread(MainActivity.this::pauseNativeListeningForReply);
        }

        @JavascriptInterface
        public void endVoiceConversation() {
            runOnUiThread(MainActivity.this::stopNativeListening);
        }

        @JavascriptInterface
        public void speak(String text) {
            String safeText = text == null ? "" : text.trim();
            if (safeText.isEmpty()) return;
            if (safeText.length() > 2500) safeText = safeText.substring(0, 2500);
            final String toSpeak = safeText;
            runOnUiThread(() -> {
                voiceRequestInProgress = false;
                if (textToSpeech == null || !ttsReady) {
                    pendingSpeechText = toSpeak;
                    notifyVoice("onStatus", "सारथी की आवाज़ सेवा तैयार हो रही है; जवाब तैयार होते ही बोलूँगी।");
                    return;
                }
                try {
                    boolean hindiText = toSpeak.matches("(?s).*[ऀ-ॿ].*");
                    Locale language = hindiText ? new Locale("hi", "IN") : new Locale("en", "IN");
                    int languageResult = textToSpeech.setLanguage(language);
                    if (languageResult == TextToSpeech.LANG_MISSING_DATA
                            || languageResult == TextToSpeech.LANG_NOT_SUPPORTED) {
                        notifyVoice("onError", hindiText
                                ? "फ़ोन में हिंदी बोलने की आवाज़ उपलब्ध नहीं है। Android की Text-to-Speech सेटिंग में हिंदी आवाज़ इंस्टॉल करें।"
                                : "फ़ोन में English बोलने की आवाज़ उपलब्ध नहीं है। Android की Text-to-Speech सेटिंग में English आवाज़ इंस्टॉल करें।");
                        if (voiceConversationActive) notifyVoice("onSpeechComplete", "");
                        return;
                    }

                    Voice selectedVoice = hindiText ? localHindiVoice : localEnglishVoice;
                    if (selectedVoice != null) textToSpeech.setVoice(selectedVoice);
                    textToSpeech.setSpeechRate(0.94f);
                    textToSpeech.setPitch(1.04f);
                    final String currentUtteranceId = "sarathi-local-voice-" + (++speechUtteranceSequence);
                    activeSpeechUtteranceId = currentUtteranceId;
                    textToSpeech.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                        @Override public void onStart(String utteranceId) {}
                        @Override public void onDone(String utteranceId) {
                            mainHandler.post(() -> {
                                if (!currentUtteranceId.equals(activeSpeechUtteranceId)) return;
                                activeSpeechUtteranceId = null;
                                if (voiceConversationActive) notifyVoice("onSpeechComplete", "");
                            });
                        }
                        @Override public void onError(String utteranceId) {
                            mainHandler.post(() -> {
                                if (!currentUtteranceId.equals(activeSpeechUtteranceId)) return;
                                activeSpeechUtteranceId = null;
                                if (voiceConversationActive) {
                                    notifyVoice("onStatus", "जवाब की आवाज़ में रुकावट आई। अब आप बोल सकते हैं।");
                                    notifyVoice("onSpeechComplete", "");
                                } else {
                                    notifyVoice("onError", "जवाब बोलने में समस्या हुई। फ़ोन की Text-to-Speech आवाज़ और मीडिया वॉल्यूम जाँचें।");
                                }
                            });
                        }
                        @Override public void onStop(String utteranceId, boolean interrupted) {
                            // QUEUE_FLUSH can stop an older utterance while a newer
                            // reply is starting. Do not reopen the microphone here:
                            // onDone/onError for the active utterance owns resumption.
                        }
                    });
                    int result = textToSpeech.speak(toSpeak, TextToSpeech.QUEUE_FLUSH, null, currentUtteranceId);
                    if (result == TextToSpeech.ERROR) {
                        notifyVoice("onError", "जवाब बोलना शुरू नहीं हुआ। फ़ोन की Text-to-Speech सेटिंग जाँचें।");
                        if (voiceConversationActive) notifyVoice("onSpeechComplete", "");
                    }
                } catch (Exception error) {
                    if (voiceConversationActive) notifyVoice("onSpeechComplete", "");
                    else notifyVoice("onError", "जवाब बोलना शुरू नहीं हो सका। फ़ोन की Text-to-Speech सेटिंग जाँचें।");
                }
            });
        }

        @JavascriptInterface
        public void stopSpeaking() {
            runOnUiThread(() -> {
                activeSpeechUtteranceId = null;
                if (textToSpeech != null) textToSpeech.stop();
            });
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        activityResumed = true;
        if (nativeListeningPausedForAppPause && voiceConversationActive) {
            nativeListeningPausedForAppPause = false;
            if (!voiceRequestInProgress) startListening();
        }
    }

    @Override
    protected void onPause() {
        activityResumed = false;
        if (voiceConversationActive && !speechActivityFallbackLaunched) {
            nativeListeningPausedForAppPause = true;
            if (voiceRecognitionRetry != null) mainHandler.removeCallbacks(voiceRecognitionRetry);
            voiceRecognitionRetry = null;
            pauseNativeListeningForReply();
        }
        super.onPause();
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == REQUEST_SPEECH_ACTIVITY) {
            speechActivityFallbackLaunched = false;
            ArrayList<String> matches = resultCode == RESULT_OK && data != null
                    ? data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS) : null;
            if (matches != null && !matches.isEmpty() && matches.get(0) != null
                    && !matches.get(0).trim().isEmpty()) {
                notifyVoice("onResult", matches.get(0).trim());
            } else {
                notifyVoice("onError", resultCode == RESULT_CANCELED
                        ? "आवाज़ पहचान रद्द कर दी गई।" : "आवाज़ से शब्द नहीं मिले। फिर कोशिश करें।");
            }
            return;
        }
        if (requestCode == REQUEST_FILE_CHOOSER && filePathCallback != null) {
            Uri[] results = resultCode == RESULT_OK && data != null
                ? WebChromeClient.FileChooserParams.parseResult(resultCode, data)
                : null;
            filePathCallback.onReceiveValue(results);
            filePathCallback = null;
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        if (speechRecognizer != null) {
            speechRecognizer.cancel();
            speechRecognizer.destroy();
            speechRecognizer = null;
        }
        if (textToSpeech != null) {
            textToSpeech.stop();
            textToSpeech.shutdown();
            textToSpeech = null;
        }
        if (filePathCallback != null) {
            filePathCallback.onReceiveValue(null);
            filePathCallback = null;
        }
        if (webView != null) {
            webView.removeJavascriptInterface("SarathiNative");
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }
}
