from django.urls import path, include
from core.views import UserView, loginview, RefreshTokenView, welcomeview, changepasswordview, passwordchangelink, resetpasswordview, logoutview, ActivateAccountView,FeaturesView,LocationsView,ReviewsView,GoogleLoginView,ProfessionalApplicationView,ConversationListView,ConversationMessagesView

urlpatterns = [
    path("register/", UserView.as_view(), name="register"),
    path("login/", loginview.as_view(), name="login"),
    path("token/refresh/", RefreshTokenView.as_view(), name="token_refresh"),
    path("welcome/", welcomeview.as_view(), name="welcome"),
    path("google-login/", GoogleLoginView.as_view(), name="google-login"),
    path("logout/", logoutview.as_view(), name="logout"),
    path("change_password/", changepasswordview.as_view(), name="changepassword"),
    path("reset/", passwordchangelink.as_view(), name='password_reset'),
    path('pass_reset/<uid>/<token>/', resetpasswordview.as_view(), name='password_reset_confirm'),
    path('activate/<uidb64>/<token>/', ActivateAccountView.as_view(), name='activate'),
    path("features/",FeaturesView.as_view(),name = "features"),
    path("professional-application/", ProfessionalApplicationView.as_view(), name="professional-application"),
    path("messages/conversations/", ConversationListView.as_view(), name="conversation-list"),
    path("messages/conversations/<int:conversation_id>/", ConversationMessagesView.as_view(), name="conversation-messages"),
    path("locations/", LocationsView.as_view(), name="locations"),
    path("features/<int:feature_id>/reviews/", ReviewsView.as_view(), name="feature-reviews")
    
]