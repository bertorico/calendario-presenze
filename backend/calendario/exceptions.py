"""
Eccezioni personalizzate per l'applicazione calendario.
"""


class CalendarioException(Exception):
    """Eccezione base per l'applicazione calendario."""
    
    def __init__(self, message="Errore nell'applicazione calendario"):
        self.message = message
        super().__init__(self.message)


class SaldoInsufficienteError(CalendarioException):
    """Errore quando il saldo di ore non è sufficiente per il permesso richiesto."""
    
    def __init__(self, tipo_permesso, saldo_attuale, ore_richieste):
        self.tipo_permesso = tipo_permesso
        self.saldo_attuale = saldo_attuale
        self.ore_richieste = ore_richieste
        message = (
            f"Saldo insufficiente per {tipo_permesso}: "
            f"disponibili {saldo_attuale}h, richieste {ore_richieste}h"
        )
        super().__init__(message)


class PermessoSovrappostoError(CalendarioException):
    """Errore quando si tenta di creare un permesso sovrapposto a uno esistente."""

    def __init__(self, data, orario_esistente):
        self.data = data
        self.orario_esistente = orario_esistente
        message = (
            f"Permesso sovrapposto il {data}: "
            f"esiste già un permesso dalle {orario_esistente}"
        )
        super().__init__(message)


class PermessoDiversoTipoError(CalendarioException):
    """Errore quando esiste già un permesso di tipo diverso nello stesso giorno."""

    def __init__(self, data, tipo_esistente_display):
        self.data = data
        self.tipo_esistente_display = tipo_esistente_display
        message = (
            f"Il giorno {data.strftime('%d %m')} hai già un permesso di tipo "
            f"'{tipo_esistente_display}'. "
            "\n Non è possibile inserire due tipi di permesso diversi nello stesso giorno."
        )
        super().__init__(message)


class DataNonValidaError(CalendarioException):
    """Errore per date non valide (troppo vecchie o future)."""
    pass


class OrarioNonValidoError(CalendarioException):
    """Errore per orari non validi."""
    pass


class PermissioneNegataError(CalendarioException):
    """Errore quando l'utente non ha i permessi necessari."""
    
    def __init__(self, azione):
        self.azione = azione
        message = f"Permesso negato per l'azione: {azione}"
        super().__init__(message)