const translations = {
  zh: {
    nav: {
      brand: "时扣",
      support: "获得支持",
      workflowGuide: "使用指南",
      download: "下载",
      privacy: "隐私安全"
    },
    hero: {
      title: "从手腕开始录音。<br>让重点自己留下。",
      subtitle: "时扣是专为 iPhone 与智能手表打造的私密会议助手。抬腕录音，互点两下秒打时间戳，设备本地离线转写，并把会议纪要变成下一步行动。",
      "primary-btn": "前往 App Store 下载",
      "secondary-btn": "了解核心体验"
    },
    store: {
      kicker: "核心体验",
      title: "从手腕记录，到手机整理",
      subtitle: "时扣围绕一个清晰流程设计：在手表上开始录音，听到重点时标记，回到手机本地转写，再生成会议纪要并整理后续行动。",
      slides: {
        1: "抬腕录音",
        2: "重点标记",
        3: "离线转写",
        4: "离线 AI 摘要"
      }
    },
    features: {
      watch: {
        tag: "手表开录",
        title: "抬腕录音",
        desc: "开会、培训、电话沟通时不用掏手机。直接抬腕一键开启独立录音，双手仍然留给现场；结束后回到手机继续整理。"
      },
      privacy: {
        tag: "私密转写",
        title: "本地离线转写<br>音频不上传",
        desc: "语音转文字在设备本地完成，无需联网。会议音频不会发到时扣服务器，内部讨论和客户信息都留在你的设备上。"
      },
      merge: {
        tag: "重点回放",
        title: "互点两下<br>记住关键时刻",
        desc: "听到决策、报价、任务分配或确认信息时，互点两下秒打时间戳。回放时点击重点直接跳到那一刻，不再拖着进度条找答案。"
      },
      import: {
        tag: "会议行动整理",
        title: "从纪要到下一步行动",
        desc: "用本机 Local AI 或你配置的 AI 端点生成纪要，再把负责人、截止时间和安排整理成可编辑的后续事项。",
        note: "在 iPhone 上保持时扣打开并生成会议纪要，纪要会自动带上标题和标签，之后更容易找到这场会。"
      },
      reminders: {
        tag: "后续提醒",
        title: "别让会议决定停在纪要里",
        desc: "从会议纪要生成可编辑提醒，确认负责人和截止时间后再保存，让下一步真正有人跟进。"
      },
      calendar: {
        tag: "日历草稿",
        title: "先检查，再放进日历",
        desc: "将会议中的时间安排整理为日历草稿，检查时间与参与人，只保存真正需要的日程。"
      }
    },
    workflow: {
      kicker: "实际使用流程",
      title: "从手表录音，到手机里的可执行纪要",
      intro: "按这个顺序整理一场会议，重点标记、转写和后续行动都能对应回原始录音。",
      step1: "开始录音：在 Apple Watch 上开启独立录音，让 iPhone 留在口袋里。",
      step2: "标记重点：听到决定、报价或任务分配时，在手表上使用双指互点标记时间点。",
      step3: "回到 iPhone：查看录音并使用设备端语音识别转写。转写在设备本地完成；音频不会上传到时扣服务器。",
      step4: "整理下一步：用本机 Local AI 或你配置的 AI 端点生成纪要和行动项，并整理为可编辑的后续提醒或日历草稿。",
      step5: {
        title: "先核对原话，再发待办",
        desc: "打开行动项对应的转写引用，核对会议里真正说过的负责人和截止时间。确认后，再分享带引文纪要，或保存提醒与日历草稿。",
        example: {
          title: "虚构会议示例",
          sourceLabel: "会议原话",
          source: "这一版产品页由小明负责，周五前交预览。",
          actionLabel: "提取行动项",
          action: "小明：周五前提交产品页预览。",
          verifyLabel: "核对结果",
          verify: "点击引用回到转写，确认负责人 = 小明、截止 = 周五。核对无误后，可分享带引文纪要，或保存后续提醒与日历草稿。"
        }
      },
      guideLink: "查看手表同步与离线指南"
    },
    otherApps: {
      title: "更多应用"
    },
    footer: {
      privacy: "隐私政策",
      terms: "使用条款",
      support: "应用支持",
      workflowGuide: "手表同步指南",
      allProducts: "全部产品与开源项目"
    },
    crossPromo: {
      ariaLabel: "由 HDDevTeam 打造的其他工具",
      heading: "更多 HDDevTeam 应用",
      links: '<a href="https://scriptpace.github.io/">稿随</a> · <a href="https://inspiration-draft.github.io/">灵感树洞</a> · <a href="https://displayset.github.io/">DisplayPreset</a>'
    }
  },
  en: {
    nav: {
      brand: "WristMark",
      support: "Support",
      workflowGuide: "User Guide",
      download: "Download",
      privacy: "Privacy"
    },
    hero: {
      title: "Record from your wrist.<br>Keep every key moment.",
      subtitle: "WristMark is a private meeting companion for iPhone and your watch. Record from your wrist, tap to timestamp key moments, transcribe offline on device, and turn meeting notes into next steps.",
      "primary-btn": "Download on the App Store",
      "secondary-btn": "Explore the Workflow"
    },
    store: {
      kicker: "Core Workflow",
      title: "The whole flow: wrist recording to private notes",
      subtitle: "WristMark is built around one clear flow: start recording on your watch, mark key moments as they happen, return to iPhone for offline transcription, then turn the meeting summary into follow-ups.",
      slides: {
        1: "Wrist recording",
        2: "Instant marks",
        3: "Offline text",
        4: "Offline AI summaries"
      }
    },
    features: {
      watch: {
        tag: "Watch recording",
        title: "Start recording on your watch",
        desc: "Meetings are not the place to fumble with your phone. Start recording from your wrist, keep your hands free, then continue review and organization on iPhone."
      },
      privacy: {
        tag: "Private transcription",
        title: "Offline transcription<br>without upload",
        desc: "Speech-to-text runs entirely on your device. Audio is never sent to a WristMark server, so confidential meetings stay on your device."
      },
      merge: {
        tag: "Key moment replay",
        title: "Quick gesture<br>to mark key moments",
        desc: "When a decision, quote, or action item appears, use a quick gesture on your watch to plant a timestamp. During playback, jump to that exact moment in one tap."
      },
      import: {
        tag: "Actionable meeting notes",
        title: "Turn meeting notes into next steps",
        desc: "Generate notes with on-device Local AI or your configured endpoint, then turn owners, due dates, and plans into editable follow-ups.",
        note: "Keep WristMark open on your iPhone while it generates a meeting summary, and it will add a title and tags so you can find it later."
      },
      reminders: {
        tag: "Follow-up reminders",
        title: "Keep decisions moving after the meeting",
        desc: "Create editable reminders from your meeting summary, confirm the owner and due date, then save the next step."
      },
      calendar: {
        tag: "Calendar drafts",
        title: "Review first, then add to your calendar",
        desc: "Turn scheduling details from a meeting into calendar drafts, review the time and attendees, and save only what you need."
      }
    },
    workflow: {
      kicker: "A practical workflow",
      title: "From a watch recording to meeting notes you can act on",
      intro: "Use this sequence to keep marked moments, transcription, and follow-up items connected to the original recording.",
      step1: "Start recording: begin an independent recording on Apple Watch and keep your iPhone in your pocket.",
      step2: "Mark key moments: when a decision, quote, or task comes up, use the two-finger Double Tap gesture on your watch to add a timestamp.",
      step3: "Return to iPhone: review the recording and transcribe it with on-device speech recognition. Transcription runs locally; audio is not uploaded to a WristMark server.",
      step4: "Prepare follow-ups: use on-device Local AI or an endpoint you configured to draft meeting notes and action items, then turn them into editable reminders or calendar drafts.",
      step5: {
        title: "Verify the source words before sending the action",
        desc: "Open the transcript citation linked to an action item to verify the owner and due date actually spoken in the meeting. After your review, share cited notes or save the approved reminder or calendar draft.",
        example: {
          title: "Fictional meeting example",
          sourceLabel: "Source words",
          source: "For this product-page version, Alex owns the work and will deliver the preview by Friday.",
          actionLabel: "Extracted action",
          action: "Alex: submit the product page preview by Friday.",
          verifyLabel: "After verification",
          verify: "Open the citation to confirm owner = Alex and due date = Friday. Once confirmed, share the cited meeting notes or save the follow-up reminder or calendar draft."
        }
      },
      guideLink: "Watch Sync &amp; Offline Guide"
    },
    otherApps: {
      title: "Explore our other apps"
    },
    footer: {
      privacy: "Privacy Policy",
      terms: "Terms of Use",
      support: "Support",
      workflowGuide: "Watch Sync Guide",
      allProducts: "All products and open-source projects"
    },
    crossPromo: {
      ariaLabel: "More tools from HDDevTeam",
      heading: "More apps from HDDevTeam",
      links: '<a href="https://scriptpace.github.io/">ScriptPace</a> · <a href="https://inspiration-draft.github.io/">InspirationDraft</a> · <a href="https://displayset.github.io/">DisplayPreset</a>'
    }
  }
};

let currentLang = 'zh';

const appStoreLinks = {
  zh: "https://apps.apple.com/cn/app/%E6%97%B6%E6%89%A3/id6762519498",
  en: "https://apps.apple.com/us/app/wristmark/id6762519498"
};

const workflowGuideLinks = {
  zh: "watch-to-iphone-workflow.html",
  en: "en/watch-to-iphone-workflow.html"
};

const pageMeta = {
  zh: {
    siteName: "时扣 WristMark",
    title: "时扣 WristMark — Apple Watch 私密会议录音、离线转写与行动纪要",
    description: "时扣 WristMark 是专为 Apple Watch 与 iPhone 打造的私密会议录音与纪要助手：抬腕独立录音并用双指互点标记重点，回到 iPhone 后本地离线转写音频不上传，支持打开原文引用核对负责人与截止时间，生成带引文会议纪要、提醒与日历草稿，让每次会议决定真正落地。"
  },
  en: {
    siteName: "WristMark",
    title: "WristMark — Watch Recording & Offline Meeting Notes",
    description: "Private meeting companion for Apple Watch and iPhone: record from your wrist, transcribe offline on device, verify cited owners, and save follow-ups."
  }
};

const workflowImageAlt = {
  zh: [
    "时扣界面：抬腕开始会议录音",
    "时扣界面：互点两下标记重点",
    "时扣界面：本地离线转写",
    "时扣界面：本机离线 AI 摘要"
  ],
  en: [
    "WristMark interface: start recording from Apple Watch",
    "WristMark interface: Double Tap to mark key moments",
    "WristMark interface: offline transcription on iPhone",
    "WristMark interface: on-device offline AI summaries"
  ]
};

const featureImages = {
  zh: {
    watch: "screenshoots/cn/aw_firstpage.png",
    privacy: "screenshoots/cn/phone_meeting_details_dark.png",
    merge: "screenshoots/cn/aw_recording.png",
    import: "screenshoots/cn/phone_settings_dark.png"
  },
  en: {
    watch: "screenshoots/en/aw_firstpage.png",
    privacy: "screenshoots/en/phone_meeting_detail_dark.png",
    merge: "screenshoots/en/aw_recording.png",
    import: "screenshoots/en/phone_settings_dark.png"
  }
};

const featureImageAlt = {
  zh: {
    watch: "手表录音首页",
    privacy: "会议详情界面",
    merge: "手表录音中界面",
    import: "私有 AI 设置界面"
  },
  en: {
    watch: "Apple Watch recording screen",
    privacy: "Meeting details screen",
    merge: "Apple Watch recording in progress",
    import: "Private AI settings screen"
  }
};

const brandIconAlt = {
  zh: "时扣图标",
  en: "WristMark app icon"
};

function toggleLang() {
  currentLang = currentLang === 'zh' ? 'en' : 'zh';
  document.getElementById('lang-btn').innerText = currentLang === 'zh' ? 'English' : 'Chinese';
  document.documentElement.lang = currentLang === 'zh' ? 'zh-Hans' : 'en';
  applyTranslations();
  updateMeta();
  updateImages();
  updateAppStoreLinks();
  updateWorkflowGuideLinks();
  updateAppDirectoryLanguage();
  updateCrossPromoLanguage();
}

function applyTranslations() {
  const elements = document.querySelectorAll('[data-i18n]');
  elements.forEach(el => {
    const key = el.getAttribute('data-i18n');
    const keys = key.split('.');
    let translation = translations[currentLang];

    for (const k of keys) {
      if (translation[k]) {
        translation = translation[k];
      } else {
        translation = null;
        break;
      }
    }

    if (translation) {
      el.innerHTML = translation;
    }
  });
}

function updateImages() {
  const brandIcon = document.querySelector('[data-brand-icon]');
  if (brandIcon) {
    brandIcon.alt = brandIconAlt[currentLang];
  }

  const outputFolder = currentLang === 'zh' ? 'zh-Hans' : 'en';
  document.querySelectorAll('[data-workflow-image]').forEach((img) => {
    const index = Number(img.dataset.workflowImage);
    img.src = `appstore/fancy-screenshots/output/${outputFolder}/iphone-6.9-${String(index).padStart(2, '0')}.png`;
    img.alt = workflowImageAlt[currentLang][index - 1];
  });

  document.querySelectorAll('[data-feature-image]').forEach((img) => {
    const key = img.dataset.featureImage;
    img.src = featureImages[currentLang][key];
    img.alt = featureImageAlt[currentLang][key];
  });
}

function setMetaContent(selector, content) {
  const meta = document.querySelector(selector);
  if (meta) {
    meta.setAttribute('content', content);
  }
}

function updateMeta() {
  document.title = pageMeta[currentLang].title;
  setMetaContent('meta[name="description"]', pageMeta[currentLang].description);
  setMetaContent('meta[property="og:site_name"]', pageMeta[currentLang].siteName);
  setMetaContent('meta[property="og:title"]', pageMeta[currentLang].title);
  setMetaContent('meta[property="og:description"]', pageMeta[currentLang].description);
  setMetaContent('meta[property="og:locale"]', currentLang === 'zh' ? 'zh_CN' : 'en_US');
  setMetaContent('meta[name="twitter:title"]', pageMeta[currentLang].title);
  setMetaContent('meta[name="twitter:description"]', pageMeta[currentLang].description);
}

function updateAppStoreLinks() {
  document.querySelectorAll('[data-app-store-link]').forEach((link) => {
    link.href = appStoreLinks[currentLang];
  });
}

function updateWorkflowGuideLinks() {
  document.querySelectorAll('[data-workflow-guide-link]').forEach((link) => {
    link.href = workflowGuideLinks[currentLang];
  });
}

function updateAppDirectoryLanguage() {
  document.querySelectorAll('[data-app-language]').forEach((element) => {
    element.hidden = element.dataset.appLanguage !== currentLang;
  });

  document.querySelectorAll('[data-app-url-zh][data-app-url-en]').forEach((link) => {
    link.href = currentLang === 'zh' ? link.dataset.appUrlZh : link.dataset.appUrlEn;
  });
}

function updateCrossPromoLanguage() {
  const host = document.getElementById('hddevteam-cross-promo');
  if (!host) return;

  host.dataset.lang = currentLang === 'zh' ? 'zh-Hans' : 'en';
  host.setAttribute('aria-label', translations[currentLang].crossPromo.ariaLabel);
  if (host.dataset.mounted !== 'true') return;

  const script = Array.from(document.scripts).find((item) =>
    item.src === 'https://hddevteam.github.io/assets/js/cross-promo.js'
  );
  if (!script) return;

  delete host.dataset.mounted;
  const replacement = document.createElement('script');
  replacement.src = script.src;
  replacement.defer = true;
  script.replaceWith(replacement);
}

// Init
document.addEventListener('DOMContentLoaded', () => {
  applyTranslations();
  updateMeta();
  updateImages();
  updateAppStoreLinks();
  updateWorkflowGuideLinks();
  updateAppDirectoryLanguage();
});
