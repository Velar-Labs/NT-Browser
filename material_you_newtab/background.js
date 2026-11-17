// Service worker: opens a new tab on install / toolbar click and delivers
// focus-timer notifications even when no new tab page is open.

const ALARM = 'focus-timer';

chrome.runtime.onInstalled.addListener(({ reason }) => {
  if (reason === 'install') chrome.tabs.create({});
});

chrome.action.onClicked.addListener(() => chrome.tabs.create({}));

async function scheduleFrom(settings) {
  const timer = settings?.timer;
  await chrome.alarms.clear(ALARM);
  if (timer?.running && timer.endAt > Date.now()) {
    await chrome.alarms.create(ALARM, { when: timer.endAt });
  }
}

chrome.storage.onChanged.addListener((changes, area) => {
  if (area !== 'local' || !changes.settings) return;
  const before = changes.settings.oldValue?.timer;
  const after = changes.settings.newValue?.timer;
  if (JSON.stringify(before) === JSON.stringify(after)) return;
  scheduleFrom(changes.settings.newValue);
});

// Re-arm after the browser restarts (alarms may not survive it).
chrome.runtime.onStartup.addListener(async () => {
  const { settings } = await chrome.storage.local.get('settings');
  scheduleFrom(settings);
});

chrome.alarms.onAlarm.addListener(async (alarm) => {
  if (alarm.name !== ALARM) return;
  const { settings } = await chrome.storage.local.get('settings');
  const timer = settings?.timer;
  // Ignore stale alarms (the timer was paused, reset or already handled).
  if (!timer?.running || Math.abs(timer.endAt - alarm.scheduledTime) > 2000) return;
  const focusDone = timer.mode === 'focus';
  chrome.notifications.create(`timer-${timer.endAt}`, {
    type: 'basic',
    iconUrl: 'icons/icon128.png',
    title: focusDone ? 'Focus session complete' : 'Break is over',
    message: focusDone ? `Nice work. Take a ${settings.timer.breakMin}-minute break.` : 'Ready for another focus session?',
    priority: 2,
  });
});

chrome.notifications.onClicked.addListener((id) => {
  if (id.startsWith('timer-')) {
    chrome.tabs.create({});
    chrome.notifications.clear(id);
  }
});
