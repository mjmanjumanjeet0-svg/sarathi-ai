# Sarathi AI: Manual Repair Analysis Setup

यह सुविधा केवल असफल GitHub Actions रन का सीमित, पढ़ने-मात्र AI विश्लेषण देती है। यह अपने-आप repository files नहीं बदलती, commit/PR नहीं बनाती, merge या deploy नहीं करती।

## 1. आवश्यक सेटिंग

एक मजबूत, अलग token बनाएँ (कम-से-कम 32 अक्षर)। इसे किसी chat, issue, workflow log या source file में न लिखें।

### Cloudflare Worker

Cloudflare Dashboard में Sarathi Worker खोलें और Settings → Variables and Secrets में:

- SARATHI_REPAIR_ENABLED को true नाम का सामान्य environment variable बनाएँ।
- SARATHI_REPAIR_TOKEN को Secret बनाएँ।
- GROQ_API_KEY पहले से मौजूद होना चाहिए; इस सुविधा के लिए नया AI provider key नहीं जोड़ा गया है।

SARATHI_REPAIR_TOKEN का मान GitHub वाले token के समान होना चाहिए। Save करने के बाद Worker deployment/restart लागू करें।

### GitHub repository

Repository → Settings → Secrets and variables → Actions → New repository secret:

- Name: SARATHI_REPAIR_TOKEN
- Value: Cloudflare में रखा वही token

वैकल्पिक repository variable SARATHI_WORKER_URL है। यदि इसे नहीं बनाते, workflow डिफ़ॉल्ट Worker URL इस्तेमाल करता है।

## 2. मैन्युअल विश्लेषण चलाना

1. GitHub repository के Actions टैब में Sarathi AI Manual Repair Analysis खोलें।
2. Run workflow चुनें।
3. असफल run का numeric Run ID डालें। यह असफल run के Actions URL में /runs/ के बाद वाला अंक है।
4. confirm_ai_analysis को yes तभी चुनें जब AI provider अनुरोध और संभावित API उपयोग की अनुमति हो। Default no है।
5. पूरा होने पर workflow run के Summary में रिपोर्ट देखें।

केवल चार Sarathi workflows स्वीकार होते हैं: self-test, validation, Android APK build और Cloudflare Worker deployment। Run उसी repository का और completed failure होना चाहिए।

## 3. डेटा और सुरक्षा सीमाएँ

- Workflow केवल failed workflow/job/step के नाम Worker को भेजता है।
- Raw logs, source code, repository files और GitHub secrets AI सेवा को नहीं भेजे जाते।
- GitHub token permissions actions: read और contents: read तक सीमित हैं।
- Worker अनुरोध body को stream के दौरान अधिकतम 12,000 bytes तक सीमित करता है।
- AI रिपोर्ट सुझाव मात्र है। हर सुझाव को मनुष्य द्वारा जाँचना आवश्यक है।
- कोई स्वचालित code edit, commit, pull request, merge या deployment नहीं होता।
- AI provider अनुरोध पर usage/cost हो सकता है; workflow केवल manual confirmation के बाद चलता है।

यदि token लीक होने का संदेह हो, Cloudflare और GitHub दोनों जगह उसे बदलें। कभी भी token को चैट में न भेजें।