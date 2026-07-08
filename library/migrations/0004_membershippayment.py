from django.db import migrations


class Migration(migrations.Migration):
    # No-op after squash; final link in linear chain
    dependencies = [('library', '0003_rebuild_member_model')]
    operations = []