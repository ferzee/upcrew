from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('upcrew', '0007_userbadge'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='dark_mode',
            field=models.BooleanField(default=False),
        ),
    ]
