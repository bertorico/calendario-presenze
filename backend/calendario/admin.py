from django.contrib import admin

from .models import Employee, PermessiRichiesta, SmartWorkingSchedule, SmartWorkingChange, Festivita, SaldoOre

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('user', 'data_assunzione')




admin.site.register(PermessiRichiesta)
admin.site.register(SmartWorkingSchedule)
admin.site.register(SmartWorkingChange)
admin.site.register(Festivita)
admin.site.register(SaldoOre)
