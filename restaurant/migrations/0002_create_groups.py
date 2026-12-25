from django.db import migrations


def create_groups(apps, schema_editor):
    group_model = apps.get_model('auth', 'Group')
    for name in ('Manager', 'Delivery Crew'):
        group_model.objects.get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [
        ('restaurant', '0001_initial'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]
    operations = [migrations.RunPython(create_groups, migrations.RunPython.noop)]
