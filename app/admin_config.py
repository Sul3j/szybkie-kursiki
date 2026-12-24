from django.contrib.admin.apps import AdminConfig


class KursikiAdminConfig(AdminConfig):
    default_site = "app.admin_site.KursikiAdminSite"
