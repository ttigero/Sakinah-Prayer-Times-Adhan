# الخصوصية في سكينة

تعمل المواقيت والبحث اليدوي والتذكيرات دون اتصال. لا تحتاج سكينة إلى حساب. لا توجد تحليلات استخدام أو إعلانات أو سجل تنقّل. قد تعرض الإشعارات اسم مدينتك على شاشة القفل حسب إعدادات سطح المكتب.

يُحفظ آخر موقع اعتمدته في ملف الإعدادات على جهازك، بما فيه الإحداثيات والمنطقة الزمنية والمصدر والدقة إن توفرت ووقت التحديث. تحفظ سكينة حالة التذكيرات في ملف منفصل. لا تنشر هذين الملفين عند الإبلاغ عن مشكلة.

في «الموقع الجغرافي» يمكنك تعطيل التحديد التلقائي والبحث عبر عنوان الإنترنت، ثم الضغط على «حفظ وتطبيق». لحذف الموقع اختر «الإعدادات المتقدمة للموقع» ثم «مسح الموقع المحفوظ». تتوقف إشعارات الصلاة حتى تختار موقعًا آخر وتستمر الأذكار.

يخضع طلب موقع النظام لإذن سطح المكتب. قد يتصل مزوّد النظام بالشبكة. خدمة ipwho.is اختيارية، وترى عنوان الإنترنت العام عند طلب التقدير. راجع الموقع قبل حفظه، خصوصًا عند استخدام شبكة افتراضية خاصة. لا ترسل سكينة إحداثيات جهازك إلى هذه الخدمة.

# Privacy in Sakinah

Prayer calculations, manual selection, time-zone lookup and reminders run locally. There are no user accounts, analytics, advertising, movement logs, automatic downloads or update checks. Notifications can show the city on the lock screen or in the desktop's history. Your desktop controls this.

## Local files

The configuration root is `$XDG_CONFIG_HOME` or `~/.config`. Files are stored locally in plain text. The application writes settings and state by atomic replacement with mode 0600.

- `sakinah/settings.json` stores your preferences and the last approved place, including coordinates, time zone, source, accuracy if available, and update time.
- `sakinah/state.json` holds notification timestamps, rotation and pause state. `sakinah/running.lock` prevents duplicate workers.
- `autostart/sakinah.desktop` is created only when you enable login startup.
- There is no audio import, recording or personal media library.

Under الموقع الجغرافي, turn off automatic detection and IP lookup and save. In the advanced section use مسح الموقع المحفوظ to clear the approved location and disable detection. This stops prayer alerts until you choose a new location. Athkar continue. Deleting the location cannot clear external desktop notification history or system backups.

## Optional connections

- **System location** is off by default. A manual request or enabled travel refresh asks the XDG Location portal or GeoClue for a position. The OS handles access and may contact its own positioning services. Sakinah does not scan Wi-Fi identifiers. It resolves the city and time zone offline. A reliable native position can update the approved place when automatic refresh is enabled.
- **IP lookup** requires separate opt-in and a foreground request. The HTTPS request to [ipwho.is](https://ipwhois.io/documentation) reveals the public exit IP, requested fields and Sakinah version in the user agent. Sakinah requests a success flag, latitude and longitude, without sending device coordinates. The provider's own [privacy policy](https://ipwhois.io/privacy) applies. A suggestion can be cached in memory for 30 minutes. An IP result requires confirmation and saving. VPNs and proxies can yield a different country.
- **Links** to GitHub or the Jordanian ministry calendar open in the default browser only on a click. Network-change detection listens to the system network monitor. The About text, notices and privacy summary are local.

Questions can be sent to the maintainer at hamza.obiedat@gmail.com. Please omit precise location data.
