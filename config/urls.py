from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('', include('restaurant.page_urls')),
    path('admin/', admin.site.urls),
    path('api/', include('restaurant.urls')),
    path('api/', include('djoser.urls')),
    path('', include('djoser.urls.authtoken')),
]
