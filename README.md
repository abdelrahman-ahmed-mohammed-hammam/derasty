# دراستي

منصة مراجعة عربية RTL للصف الأول الثانوي — الترم الأول (٢٠٢٦/٢٠٢٧). تعمل من ملفات JSON محلية عبر Flask وJinja2، بدون قاعدة بيانات أو حسابات أو تخزين في المتصفح.

## التشغيل

```bash
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -v
python3 app.py            # http://127.0.0.1:5000
```

الخريطة الكاملة للمسارات والسياسات والحالة الحالية في [`PROJECT_MAP.md`](PROJECT_MAP.md).

إعداد بوسترات NotebookLM Studio: ضع الصورة باسم `static/assets/<subject_id>_poster.png` فتظهر تلقائياً؛ الرياضيات بدون صورة ملصق عن قصد.

المؤلف: عبدالرحمن أحمد محمد همام.
