"""Mavjud ishxonalarga standart kataklarni yaratadi va eski yozuvlar
(job_name, izoh, qiymat) ma'lumotlarini yangi tizimga ko'chiradi.
Narx endi umumiy summa: eski yozuvlar uchun narx = qiymat × narx."""
from django.db import migrations


def forwards(apps, schema_editor):
    Workplace = apps.get_model('finance', 'Workplace')
    CustomField = apps.get_model('finance', 'CustomField')
    WorkEntry = apps.get_model('finance', 'WorkEntry')

    for wp in Workplace.objects.all():
        if wp.custom_fields.exists():
            continue
        f_job = CustomField.objects.create(workplace=wp, name='Ish nomi', order=1)
        f_note = CustomField.objects.create(workplace=wp, name='Izoh', order=2)
        for e in WorkEntry.objects.filter(workplace=wp):
            data = dict(e.custom_data or {})
            if e.job_name:
                data[str(f_job.id)] = e.job_name
            note_parts = [p for p in (e.description, e.note) if p]
            if note_parts:
                data[str(f_note.id)] = ' — '.join(note_parts)
            e.custom_data = data
            # Narx endi umumiy summa: qiymat × birlik narxi
            if e.quantity and e.quantity != 1:
                e.price = e.quantity * e.price
                e.quantity = 1
            e.save(update_fields=['custom_data', 'price', 'quantity'])


class Migration(migrations.Migration):
    dependencies = [
        ('finance', '0006_remove_workplace_label_desc_and_more'),
    ]
    operations = [
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]
