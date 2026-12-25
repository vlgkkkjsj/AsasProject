from django.contrib import admin

from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class AsasUserAdmin(UserAdmin):

    fieldsets = UserAdmin.fieldsets + (

        (
            "Asas de Papel",

            {
                "fields": (
                    "role",
                    "phone",
                    "avatar"
                )
            }

        ),

    )

    add_fieldsets = UserAdmin.add_fieldsets + (

        (
            "Asas de Papel",

            {
                "fields": (
                    "first_name",
                    "last_name",
                    "role"
                )
            }

        ),

    )

    list_display = (

        "username",
        "first_name",
        "role",
        "is_active",
        "is_staff",

    )

    list_filter = UserAdmin.list_filter + (

        "role",

    )