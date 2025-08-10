# Generated manually for performance optimization

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('calendario', '0001_initial'),
    ]

    operations = [
        # Indici per ottimizzare le query più frequenti (senza CONCURRENTLY per evitare problemi di transazione)
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS idx_permessi_date_employee ON calendario_permessirichiesta(date, employee_id);",
            reverse_sql="DROP INDEX IF EXISTS idx_permessi_date_employee;"
        ),
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS idx_permessi_leave_type_date ON calendario_permessirichiesta(leave_type, date);",
            reverse_sql="DROP INDEX IF EXISTS idx_permessi_leave_type_date;"
        ),
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS idx_smartworking_change_date ON calendario_smartworkingchange(date, employee_id);",
            reverse_sql="DROP INDEX IF EXISTS idx_smartworking_change_date;"
        ),
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS idx_saldo_ore_lookup ON calendario_saldoore(employee_id, tipo, data_riferimento);",
            reverse_sql="DROP INDEX IF EXISTS idx_saldo_ore_lookup;"
        ),
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS idx_festivita_data ON calendario_festivita(data, ricorrente);",
            reverse_sql="DROP INDEX IF EXISTS idx_festivita_data;"
        ),
    ]