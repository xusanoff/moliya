"""Eski Ishxona yozuvlarini avtomatik yaratilgan standart ishxonaga biriktiradi."""
from django.db import migrations


def assign_default_workplace(apps, schema_editor):
    Workplace = apps.get_model('finance', 'Workplace')
    WorkEntry = apps.get_model('finance', 'WorkEntry')
    user_ids = (
        WorkEntry.objects.filter(workplace__isnull=True)
        .values_list('user_id', flat=True).distinct()
    )
    for uid in user_ids:
        wp = Workplace.objects.create(user_id=uid, name='Ishxona')
        WorkEntry.objects.filter(user_id=uid, workplace__isnull=True).update(workplace=wp)


class Migration(migrations.Migration):
    dependencies = [
        ('finance', '0003_workentry_job_name_workentry_paid_amount_and_more'),
    ]
    operations = [
        migrations.RunPython(assign_default_workplace, migrations.RunPython.noop),
    ]
