from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [("guide", "0001_initial")]

    operations = [
        migrations.RemoveConstraint(
            model_name="standard",
            name="unique_standard_code",
        ),
        migrations.AddConstraint(
            model_name="standard",
            constraint=models.UniqueConstraint(fields=("family", "code", "edition"), name="unique_standard_code_edition"),
        ),
        migrations.AddField(
            model_name="family",
            name="document_types",
            field=models.JSONField(blank=True, default=list, verbose_name="tipos de documento"),
        ),
        migrations.AddField(
            model_name="standard",
            name="scoring_scheme",
            field=models.JSONField(blank=True, default=dict, verbose_name="esquema de evaluación"),
        ),
        migrations.AddField(
            model_name="evaluation",
            name="scoring_scheme",
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.AlterField(
            model_name="standard",
            name="kind",
            field=models.CharField(max_length=40, verbose_name="tipo"),
        ),
    ]
