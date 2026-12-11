from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.shortcuts import render
from django.urls import include, path


def custom_404(request, exception):
    return render(request, "404.html", status=404)


urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("", include("users.urls")),
    path("accounts/", include("allauth.urls")),
    path("admin/", include("customadmin.urls")),
    path("products/", include("products.urls")),
    path("cart/", include("cart.urls")),
    path("orders/", include("orders.urls")),
    path("wallet/", include("wallet.urls")),
    path("offers/", include("offers.urls")),
    path("sales/", include("sales.urls")),
]

# Serve the local static and uploaded files in this app, including when
# DEBUG=False. This keeps the configured local run usable without a separate
# web server or a collectstatic step.
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = "project.urls.custom_404"
