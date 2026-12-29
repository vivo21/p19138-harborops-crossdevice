from django.urls import path

from . import views

app_name = "dispatch"

urlpatterns = [
    path("", views.home, name="home"),
    path("healthz", views.healthz, name="healthz"),
    path("api/orders/", views.api_order_list, name="api_order_list"),
    path("api/orders/<int:order_id>/", views.api_order_detail, name="api_order_detail"),
    path(
        "api/orders/<int:order_id>/transition/",
        views.api_order_transition,
        name="api_order_transition",
    ),
]
