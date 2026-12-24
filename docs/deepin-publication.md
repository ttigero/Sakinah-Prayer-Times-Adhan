<div dir="rtl" lang="ar">

# دليل تقديم سكينة 0.4.0 إلى متجر ديبين

هذا الدليل مخصّص لمالك التطبيق. افتح [منصة التقديم المجتمعي](https://appdelivery.deepin.org.cn/) وراجع [شروط النشر](https://www.deepin.org/en/deliver-applications/). جميع المسارات أدناه نسبية إلى مجلد `deepin-store/` بعد فك الضغط، أو `dist/deepin-store/` في نسخة المشروع المحلية.

## ١. تحقّق من الملفات والنظام المستهدف

شغّل الأمر التالي من داخل مجلد `deepin-store/` وتأكد من نجاح فحص كل ملف. احتفظ بملف ZIP لديك. **ارفع ملف DEB وحده في حقل حزمة البرنامج.**

<div dir="ltr">

```bash
sha256sum -c SHA256SUMS.txt
```

</div>

يسرد [الدليل العام، القسم الثالث](https://www.deepin.org/en/deliver-applications/) الإصدارين 20 و23 فقط. يوضح [دليل أداة التقديم](https://www.deepin.org/zh/deepin-appstore-utpublisher/) أن خيارات توافق الحزم تُحدّث من المنصة. بعد تسجيل الدخول تحقّق من توفر **Deepin 25 / 社区版V25** لحزم **DEB** على **x86-64**. إذا غاب هذا الخيار، توقّف وراجع دعم المنصة قبل الإرسال. لم تُختبر الإصدارات الأقدم ولا منصات أخرى.

## ٢. أنشئ طلبًا جديدًا

سجّل الدخول بحساب المطوّر وراجع قائمة تطبيقاتك للتحقق من عدم وجود طلب سابق للحزمة `sakinah`. اختر تقديم تطبيق جديد، واختر لغة إدخال بيانات العرض. تختلف تسميات الحقول باختلاف لغة المنصة. قارِن البيانات التي تستخرجها المنصة من الملف مع `metadata/submission-information.json`.

| حقل النموذج | القيمة أو الملف |
| --- | --- |
| حزمة البرنامج | `package/sakinah_0.4.0_all.deb` |
| اسم الحزمة والإصدار | `sakinah` · `0.4.0` |
| المعمارية | `all` كما في ترويسة Debian. اقتصر في تحديد الأنظمة المتوافقة على الهدف المختبَر أعلاه |
| اسم العرض | Sakinah – Prayer Times & Athkar من `metadata/application-name.txt` |
| التصنيف المقترح | Utilities / Tools أو أقرب فئة للأدوات في القائمة |
| منطقة التوزيع المقترحة | Other regions / 其他地区، بعد التأكد من ملاءمة البلدان التي تختارها |
| لغة واجهة التطبيق | العربية فقط |
| الصفة والمطوّر | مؤلف التطبيق ومشرفه · Hamza Obiedat |
| بريد التواصل | hamza.obiedat@gmail.com |
| الموقع والمستودع | [المستودع الرسمي](https://github.com/ttigero/Sakinah-Prayer-Times-Adhan) |
| التكلفة والترخيص | مجاني ومفتوح المصدر · GNU GPL الإصدار الثالث فقط · `GPL-3.0-only` |
| الكلمات المفتاحية إن توفر حقلها | `metadata/keywords.txt` |
| سياسة الخصوصية عند طلب رابط | [سياسة سكينة](https://github.com/ttigero/Sakinah-Prayer-Times-Adhan/blob/main/PRIVACY.md) |
| مصدر الإصدار | استخدم رابط المراجعة المحددة في `metadata/submission-information.json` مع إبقائه متاحًا مجانًا بجوار التنزيل |

## ٣. انسخ النصوص

انسخ محتوى كل ملف كما هو إلى الحقل الموافق. لا تضف أسطرًا إلى اسم العرض أو الوصف المختصر. املأ الإنجليزية والصينية المبسّطة حيث تطلبهما المنصة. استخدم العربية فقط إذا توفّر حقل عرض مناسب. لغة الوصف مستقلة عن لغة التطبيق.

| اللغة | الوصف المختصر | الوصف الكامل | سجل التغييرات أو ملاحظات الإصدار |
| --- | --- | --- | --- |
| الإنجليزية | `metadata/short-description-en.txt` | `metadata/full-description-en.txt` | `metadata/release-notes-en.txt` |
| الصينية المبسّطة | `metadata/short-description-zh.txt` | `metadata/full-description-zh.txt` | `metadata/release-notes-zh.txt` |
| العربية | `metadata/short-description-ar.txt` | `metadata/full-description-ar.txt` | `metadata/release-notes-ar.txt` |

النصوص جاهزة للنسخ. يبيّن `verification/materials.md` عدد أحرف كل حقل. حدّ الاسم 60 حرفًا، والملخص 100، والوصف وملاحظات الإصدار 1000 لكل منهما.

## ٤. أضف الأيقونة والصور

اختر `icons/sakinah-512.png` للأيقونة. تتوفر مقاسات بديلة في `icons/sakinah-256.png` و`icons/sakinah-128.png` و`icons/sakinah-96.png`. جميعها من الشعار الأصلي بخلفية شفافة.

ارفع الصور الخمس التالية بالترتيب. مقاس كل صورة 1500 × 1000 بكسل وأقل من 2 ميغابايت. تعرض الصور جلسة معزولة تستخدم الرياض مثالًا.

1. `screenshots/01-prayer-times.png` — الرئيسية ومواقيت اليوم والعد التنازلي.
2. `screenshots/02-location-settings.png` — الموقع والمنطقة الزمنية.
3. `screenshots/03-prayer-calculations.png` — طرق الحساب وفروق الدقائق.
4. `screenshots/04-athkar-settings.png` — الأذكار وساعات الهدوء.
5. `screenshots/05-dark-mode.png` — المظهر الداكن.

## ٥. راجع ثم أرسل بنفسك

- راجع المعاينة والبريد واسم الحزمة والإصدار والنظام والمنطقة. تأكد من بقاء المستودع متاحًا طوال المراجعة. لا يتطلب التطبيق حسابًا أو كلمة مرور. يمكن للمراجع اختيار مدينة يدويًا وحفظها وتجربة إشعار صامت من الإعدادات. خدمات الموقع والتشغيل عند الدخول اختيارية.
- إذا طُلب إثبات التوزيع، استخدم `licenses/LICENSE` و`licenses/copyright` و`licenses/THIRD_PARTY_NOTICES.md`. النصوص المرافقة هي `licenses/Cairo/OFL.txt` و`licenses/HijriDate/MIT.txt` و`licenses/GeoNames/CC-BY-4.0.txt` و`licenses/Unicode-CLDR/Unicode.txt` و`licenses/OpenStreetMap/ODbL.txt`. راجع `licenses/AUDIO-LICENSES.md` لجرد الصوت و`licenses/PRIVACY.md` للخصوصية.
- يضم `verification/sakinah-0.4.0-source.tar.gz` الشيفرة المطابقة وسكربتات البناء وقواعد البيانات. احتفظ بالمصدر وأتحه مع الحزمة. يوجد تقرير الاختبارات في `verification/report.md`. تحقّق من الحزمة وحدها عبر `sha256sum -c SHA256SUMS.txt` من داخل `package/`.
- هذه الملفات أدلة مساندة. أرفقها فقط في حقولها عند الطلب. بعد استيفاء متطلبات المنصة اضغط إرسال للمراجعة، واحفظ رقم الطلب وتابع حالته من صفحة تطبيقاتك. عند طلب تعديل صحّح الطلب نفسه وأعد التحقق من البصمة إذا تغيّر الملف.

</div>
