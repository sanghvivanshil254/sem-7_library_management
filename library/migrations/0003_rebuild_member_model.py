from django.db import migrations


class Migration(migrations.Migration):
    # No-op after squash; chained after membershippayment
    dependencies = [('library', '0003_membershippayment')]
    operations = []
