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


class PermessoDuplicatoTipoError(CalendarioException):
    """Errore quando esiste già un permesso dello stesso tipo nello stesso giorno."""

    def __init__(self, data, tipo_display):
        self.data = data
        self.tipo_display = tipo_display
        message = (
            f"Esiste già un permesso di tipo '{tipo_display}' "
            f"per il {data.strftime('%d/%m/%Y')}. "
            "Non è possibile inserire lo stesso tipo di permesso due volte nello stesso giorno."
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