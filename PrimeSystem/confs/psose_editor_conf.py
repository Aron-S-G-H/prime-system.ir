PROSE_EDITOR_FULL = {
    # فرمت‌های متنی
    "Bold": True,
    "Italic": True,
    "Underline": True,
    "Strike": True,
    "Subscript": True,
    "Superscript": True,
    "Code": True,

    # ساختار
    "Heading": {
        "levels": [1, 2, 3, 4],          # h1 تا h4
    },
    "Blockquote": True,
    "HorizontalRule": True,
    "HardBreak": True,

    # لیست‌ها
    "BulletList": True,
    "OrderedList": True,
    "ListItem": True,

    # لینک
    "Link": {
        "enableTarget": True,             # امکان باز شدن در تب جدید
        "protocols": ["http", "https", "mailto"],
    },

    # جدول
    "Table": True,
    "TableRow": True,
    "TableHeader": True,
    "TableCell": True,

    # تصویر + کپشن
    "Figure": True,                       # به‌صورت خودکار Image و Caption را هم فعال می‌کند
    "Caption": True,
    "Image": True,
    # قابلیت‌های ادیتور
    "History": True,                      # Undo / Redo
    "HTML": True,                         # مشاهده/ویرایش HTML
    "SpecialCharacters": True,
}