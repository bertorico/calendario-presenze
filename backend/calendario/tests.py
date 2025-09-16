from django.test import TestCase
from django.contrib.auth.models import User
from datetime import date, time
from .models import Employee, PermessiRichiesta
from .constants import PAUSA_PRANZO_INIZIO, PAUSA_PRANZO_FINE


class TestCalcoloOreEffettive(TestCase):
    """Test per il metodo calcola_ore_effettive migliorato."""

    def setUp(self):
        """Setup test data."""
        # Crea utente e dipendente standard
        self.user = User.objects.create_user(
            username='testuser',
            first_name='Test',
            last_name='User'
        )
        self.employee = Employee.objects.create(
            user=self.user,
            orario_inizio_mattina=time(9, 0),
            orario_fine_mattina=time(13, 0),
            orario_inizio_pom=time(14, 0),
            orario_fine_pom=time(18, 0)
        )

        # Crea dipendente con orari personalizzati (come Roberto Fallani)
        self.user_custom = User.objects.create_user(
            username='roberto.fallani',
            first_name='Roberto',
            last_name='Fallani'
        )
        self.employee_custom = Employee.objects.create(
            user=self.user_custom,
            orario_inizio_mattina=time(8, 30),
            orario_fine_mattina=time(13, 30),  # Pausa 13:30-14:00
            orario_inizio_pom=time(14, 0),
            orario_fine_pom=time(17, 30)
        )

    def test_calcolo_senza_employee(self):
        """Test calcolo con pausa standard quando employee è None."""
        data_test = date(2025, 1, 15)
        ore = PermessiRichiesta.calcola_ore_effettive(
            data_test, time(9, 0), time(17, 0), None
        )
        # 8 ore totali - 0.5 ore pausa standard (13:00-13:30) = 7.5 ore
        self.assertEqual(ore, 7.5)

    def test_calcolo_con_employee_orari_standard(self):
        """Test calcolo con dipendente con orari standard."""
        data_test = date(2025, 1, 15)
        ore = PermessiRichiesta.calcola_ore_effettive(
            data_test, time(9, 0), time(18, 0), self.employee
        )
        # 9 ore totali - 1 ora pausa (13:00-14:00) = 8 ore
        self.assertEqual(ore, 8.0)

    def test_calcolo_con_employee_orari_personalizzati(self):
        """Test calcolo con dipendente con orari personalizzati (Roberto Fallani)."""
        data_test = date(2025, 1, 15)
        ore = PermessiRichiesta.calcola_ore_effettive(
            data_test, time(8, 30), time(17, 30), self.employee_custom
        )
        # 9 ore totali - 0.5 ore pausa (13:30-14:00) = 8.5 ore
        self.assertEqual(ore, 8.5)

    def test_validazione_input_data_invalida(self):
        """Test validazione che data sia oggetto date."""
        with self.assertRaises(TypeError):
            PermessiRichiesta.calcola_ore_effettive(
                "2025-01-15", time(9, 0), time(17, 0), None
            )

    def test_validazione_input_orari_invalidi(self):
        """Test validazione che ora_inizio < ora_fine."""
        with self.assertRaises(ValueError):
            PermessiRichiesta.calcola_ore_effettive(
                date(2025, 1, 15), time(17, 0), time(9, 0), None
            )

    def test_dipendente_con_orari_mancanti(self):
        """Test fallback quando dipendente ha orari None."""
        # Crea dipendente con orari mancanti
        user_incomplete = User.objects.create_user(username='incomplete')
        employee_incomplete = Employee.objects.create(
            user=user_incomplete,
            orario_inizio_mattina=time(9, 0),
            orario_fine_mattina=None,  # ⚠️ Campo mancante
            orario_inizio_pom=time(14, 0),
            orario_fine_pom=time(18, 0)
        )

        data_test = date(2025, 1, 15)
        ore = PermessiRichiesta.calcola_ore_effettive(
            data_test, time(9, 0), time(17, 0), employee_incomplete
        )
        # Dovrebbe usare pausa standard: 8 ore - 0.5 = 7.5 ore
        self.assertEqual(ore, 7.5)

    def test_dipendente_con_orari_inconsistenti(self):
        """Test fallback quando orari dipendente sono logicamente errati."""
        # Crea dipendente con orari inconsistenti
        user_invalid = User.objects.create_user(username='invalid')
        employee_invalid = Employee.objects.create(
            user=user_invalid,
            orario_inizio_mattina=time(9, 0),
            orario_fine_mattina=time(15, 0),    # ⚠️ Finisce dopo inizio pomeriggio
            orario_inizio_pom=time(14, 0),      # ⚠️ Inizia prima della fine mattina
            orario_fine_pom=time(18, 0)
        )

        data_test = date(2025, 1, 15)
        ore = PermessiRichiesta.calcola_ore_effettive(
            data_test, time(9, 0), time(17, 0), employee_invalid
        )
        # Dovrebbe usare pausa standard: 8 ore - 0.5 = 7.5 ore
        self.assertEqual(ore, 7.5)

    def test_helper_get_pausa_pranzo_orari(self):
        """Test funzione helper _get_pausa_pranzo_orari."""
        # Test con employee None
        inizio, fine = PermessiRichiesta._get_pausa_pranzo_orari(None)
        self.assertEqual(inizio, PAUSA_PRANZO_INIZIO)
        self.assertEqual(fine, PAUSA_PRANZO_FINE)

        # Test con employee valido
        inizio, fine = PermessiRichiesta._get_pausa_pranzo_orari(self.employee_custom)
        self.assertEqual(inizio, time(13, 30))
        self.assertEqual(fine, time(14, 0))
