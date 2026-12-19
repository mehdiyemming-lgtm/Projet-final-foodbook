import django.db.models.deletion
from django.db import migrations, models


def remplir_et_dedoublonner(apps, schema_editor):
    """Copie date/créneau dans chaque affectation et retire les doublons existants.

    Si une même table était déjà affectée deux fois sur le même créneau, on garde
    l'affectation de la réservation la plus ancienne ; l'autre réservation repasse
    « en attente d'affectation ». Les affectations des réservations annulées ou
    refusées sont supprimées, car ces réservations n'occupent plus de table.
    """
    Affectation = apps.get_model("reservations", "Affectation")

    Affectation.objects.filter(
        reservation__statut__in=["annulee", "refusee"]
    ).delete()

    deja_vues = set()
    for aff in Affectation.objects.select_related("reservation").order_by(
        "reservation__date_creation", "reservation_id", "id"
    ):
        cle = (aff.table_id, aff.reservation.date, aff.reservation.creneau_id)
        if cle in deja_vues:
            aff.delete()
            continue
        deja_vues.add(cle)
        aff.date = aff.reservation.date
        aff.creneau_id = aff.reservation.creneau_id
        aff.save(update_fields=["date", "creneau"])


class Migration(migrations.Migration):

    dependencies = [
        ("reservations", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="affectation",
            name="date",
            field=models.DateField(editable=False, null=True, verbose_name="Date"),
        ),
        migrations.AddField(
            model_name="affectation",
            name="creneau",
            field=models.ForeignKey(
                editable=False,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="affectations",
                to="reservations.creneau",
                verbose_name="Créneau",
            ),
        ),
        migrations.RunPython(remplir_et_dedoublonner, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="affectation",
            name="date",
            field=models.DateField(editable=False, verbose_name="Date"),
        ),
        migrations.AlterField(
            model_name="affectation",
            name="creneau",
            field=models.ForeignKey(
                editable=False,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="affectations",
                to="reservations.creneau",
                verbose_name="Créneau",
            ),
        ),
        migrations.AddConstraint(
            model_name="affectation",
            constraint=models.UniqueConstraint(
                fields=("table", "date", "creneau"),
                name="unique_table_date_creneau",
                violation_error_message="Cette table est déjà réservée sur ce créneau.",
            ),
        ),
    ]
