from django.shortcuts import get_object_or_404, render
from django.contrib import messages
from django.core.exceptions import ValidationError
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from .serializers import UserSerializer, loginserializer,welcomeSerializer,ChangePasswordSerializer,linkserializer, resetpasswordserializer,FeaturesSerializer,ReviewSerializer,ReviewCreateSerializer,MessageCreateSerializer
from django.contrib.auth import authenticate
from django.contrib.auth.models import update_last_login
from .error import AccountErrorRenderer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.views import TokenRefreshView as SimpleJWTTokenRefreshView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import FormParser, MultiPartParser
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db.models import F, Q
from django.db.models import Avg
from rest_framework_simplejwt.tokens import  RefreshToken
from django.utils.encoding import force_bytes, force_str
from django.utils import timezone
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.contrib.auth.tokens import default_token_generator
from .models import user,Features,Review,Conversation,Message
from .forms import ProfessionalForm
from .utils import send_activation_email
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from django.conf import settings
import secrets
from django.db import transaction
from django.db import DatabaseError


def get_tokens_for_user(user):
    if not user.is_active:
      raise AuthenticationFailed("User is not active")

    refresh = RefreshToken.for_user(user)

    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }

class UserView(APIView):
    renderer_classes = [AccountErrorRenderer]
    def post(self, request):
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid(raise_exception=True):
            new_user = serializer.save()
            uid = urlsafe_base64_encode(force_bytes(new_user.pk))
            token = default_token_generator.make_token(new_user)
            activation_url = f"https://merowiki.com/activate/{uid}/{token}/"
            send_activation_email(new_user.email, activation_url)
            return Response({'msg': 'Registration successful. Please check your email to activate your account.'}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
class ActivateAccountView(APIView):
    renderer_classes = [AccountErrorRenderer]
    
    def get(self, request, uidb64, token):
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user_obj = user.objects.get(pk=uid)
            
            if user_obj.is_active:
                return Response({'msg': 'Account is already activated'}, status=status.HTTP_400_BAD_REQUEST)

            if default_token_generator.check_token(user_obj, token):
                user_obj.is_active = True
                user_obj.save()
                return Response({'msg': 'Account activated successfully! You can now login.'}, status=status.HTTP_200_OK)
            else:
                return Response({'msg': 'Activation link is invalid or has expired.'}, status=status.HTTP_400_BAD_REQUEST)

        except (TypeError, ValueError, OverflowError, user.DoesNotExist):
            return Response({'msg': 'Activation link is invalid or has expired.'}, status=status.HTTP_400_BAD_REQUEST)



# Create your views here.
class loginview(APIView):
    renderer_classes = [AccountErrorRenderer]
    def post(self, request):
        serializer=loginserializer(data=request.data)
        if serializer.is_valid(raise_exception=True):
            email=serializer.validated_data.get('email')
            password=serializer.validated_data.get('password')
            user=authenticate(email=email, password=password)
            if user is None:
                return Response({'msg':'invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
            else:
                update_last_login(None, user)
                token=get_tokens_for_user(user)
                return Response({'msg':'login successful', 'token': token}, status=status.HTTP_200_OK)

        return Response({'msg':'login failed'}, status=status.HTTP_400_BAD_REQUEST)


class RefreshTokenView(SimpleJWTTokenRefreshView):
    permission_classes = [AllowAny]
    authentication_classes = []
    renderer_classes = [AccountErrorRenderer]
    
class welcomeview(APIView):
    renderer_classes = [AccountErrorRenderer]
    permission_classes = [IsAuthenticated]
    def get (self, request):
        serializer=welcomeSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)
     
class logoutview(APIView):
    renderer_classes = [AccountErrorRenderer]
    permission_classes = [IsAuthenticated]
    def post(self, request):
        try:
            refreshtoken=request.data.get('refresh')
            token=RefreshToken(refreshtoken)
            token.blacklist()
            return Response({'msg':'logout successful'}, status=status.HTTP_205_RESET_CONTENT)
        except Exception as e:
            return Response({'msg':'logout failed'}, status=status.HTTP_400_BAD_REQUEST)



class changepasswordview(APIView):
    renderer_classes = [AccountErrorRenderer]
    permission_classes = [IsAuthenticated]
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'user': request.user})
        if serializer.is_valid(raise_exception=True):
            serializer.save()
            return Response({'msg':'password changed successfully'}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

class passwordchangelink(APIView):
    renderer_classes = [AccountErrorRenderer]
    def post(self, request):
        serializer=linkserializer(data=request.data)
        if serializer.is_valid(raise_exception=True):
           return Response({'msg':'password change link sent to your email'}, status=status.HTTP_200_OK)
        

class resetpasswordview(APIView):
    renderer_classes = [AccountErrorRenderer]
    def post(self,request,uid,token):
        serializer= resetpasswordserializer(data=request.data, context={'uid':uid, 'token':token})
        if serializer.is_valid(raise_exception=True):
            return Response({'msg':'password reset successful'}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class GoogleLoginView(APIView):
    renderer_classes = [AccountErrorRenderer]
    permission_classes = [AllowAny]

    def post(self, request):
        google_token = request.data.get("token")

        if not google_token:
            return Response(
                {"msg": "Google token is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Verify the token received from Google
            idinfo = id_token.verify_oauth2_token(
                google_token,
                google_requests.Request(),
                settings.GOOGLE_CLIENT_ID
            )

            email = idinfo.get("email")
            full_name = idinfo.get("name", "")
            google_id = idinfo.get("sub")

            if not email or not google_id:
                return Response(
                    {"msg": "Google account did not provide required identity details"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Extra security check
            if not idinfo.get("email_verified"):
                return Response(
                    {"msg": "Google email is not verified"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Check whether the user already exists
            try:
                user_obj = user.objects.get(email=email)

            except user.DoesNotExist:
                # Generate a random password because
                # Google users will not log in using a password
                random_password = secrets.token_urlsafe(32)

                user_obj = user.objects.create_user(
                    email=email,
                    full_name=full_name or email.split("@")[0],
                    tc=True,
                    password=random_password,
                )

                # Google authentication already verified the identity
                user_obj.is_active = True

            # Keep the verified Google subject ID on the local user record.
            user_obj.google_id = google_id
            user_obj.save()

            # Generate the SAME SimpleJWT tokens
            token = get_tokens_for_user(user_obj)

            return Response(
                {
                    "msg": "Google login successful",
                    "token": token,
                    "user": {
                        "id": user_obj.id,
                        "email": user_obj.email,
                        "full_name": user_obj.full_name,
                        "google_id": google_id,
                    }
                },
                status=status.HTTP_200_OK
            )

        except ValueError:
            return Response(
                {"msg": "Invalid or expired Google token"},
                status=status.HTTP_400_BAD_REQUEST
            )

        except Exception as e:
            print("Google Login Error:", str(e))

            return Response(
                {"msg": "Google login failed"},
                status=status.HTTP_400_BAD_REQUEST
            )


class FeaturesView(APIView):
    renderer_classes = [AccountErrorRenderer]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        category = request.query_params.get("category")
        query = request.query_params.get("q")
        location = request.query_params.get("location")

        features = Features.objects.annotate(
            avg_rating=Avg('reviews__rating')
        ).order_by(F('avg_rating').desc(nulls_last=True), 'name')

        # Filter by exact category
        if category:
            features = features.filter(category__iexact=category)

        # Search service
        if query:
            features = features.filter(
                Q(name__icontains=query)
                | Q(category__icontains=query)
                | Q(description__icontains=query)
            )

        # Filter by location
        if location:
            features = features.filter(
                location__icontains=location
            )

        serializer = FeaturesSerializer(features, many=True)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


class ProfessionalApplicationView(APIView):
    renderer_classes = [AccountErrorRenderer]
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        feature = Features.objects.filter(email=request.user.email).first()
        professional = None
        if feature:
            professional = {
                "category": feature.category,
                "name": feature.name,
                "profile": request.build_absolute_uri(feature.profile.url) if feature.profile else "",
                "cover_photo": request.build_absolute_uri(feature.cover_photo.url) if feature.cover_photo else "",
                "work_photo_1": request.build_absolute_uri(feature.work_photo_1.url) if feature.work_photo_1 else "",
                "work_photo_2": request.build_absolute_uri(feature.work_photo_2.url) if feature.work_photo_2 else "",
                "work_photo_3": request.build_absolute_uri(feature.work_photo_3.url) if feature.work_photo_3 else "",
                "work_photo_4": request.build_absolute_uri(feature.work_photo_4.url) if feature.work_photo_4 else "",
                "work_photo_5": request.build_absolute_uri(feature.work_photo_5.url) if feature.work_photo_5 else "",
                "phone": str(feature.phone),
                "description": feature.description,
                "location": feature.location,
                "is_available": feature.is_available,
            }

        return Response({
            "email": request.user.email,
            "full_name": request.user.full_name,
            "categories": [
                {"value": value, "label": label}
                for value, label in Features.CATEGORY_CHOICES
            ],
            "professional": professional,
        })

    def post(self, request):
        existing_feature = Features.objects.filter(email=request.user.email).first()
        form = ProfessionalForm(
            request.data,
            request.FILES,
            instance=existing_feature,
        )
        if not form.is_valid():
            return Response(form.errors.get_json_data(), status=status.HTTP_400_BAD_REQUEST)

        feature = form.save(commit=False)
        feature.email = request.user.email
        try:
            feature.full_clean()
        except ValidationError as error:
            return Response(error.message_dict, status=status.HTTP_400_BAD_REQUEST)
        feature.save()
        return Response(
            {"msg": "Professional profile saved successfully.", "id": feature.id},
            status=status.HTTP_200_OK if existing_feature else status.HTTP_201_CREATED,
        )


class LocationsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        locations = (
            Features.objects
            .exclude(location__isnull=True)
            .exclude(location__exact="")
            .values_list("location", flat=True)
            .distinct()
            .order_by("location")
        )

        return Response(list(locations), status=status.HTTP_200_OK)


class ReviewsView(APIView):
    renderer_classes = [AccountErrorRenderer]
    permission_classes = [IsAuthenticated]

    def get_feature(self, feature_id):
        try:
            return Features.objects.get(pk=feature_id)
        except Features.DoesNotExist:
            return None

    def get(self, request, feature_id):
        feature = self.get_feature(feature_id)
        if feature is None:
            return Response({'detail': 'Professional not found.'}, status=status.HTTP_404_NOT_FOUND)

        return Response(ReviewSerializer(feature.reviews.all(), many=True).data)

    def post(self, request, feature_id):
        feature = self.get_feature(feature_id)
        if feature is None:
            return Response({'detail': 'Professional not found.'}, status=status.HTTP_404_NOT_FOUND)
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication is required to review a professional.'}, status=status.HTTP_401_UNAUTHORIZED)

        serializer = ReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review, _ = Review.objects.update_or_create(
            user=request.user,
            feature=feature,
            defaults=serializer.validated_data,
        )
        return Response({
            'review': ReviewSerializer(review).data,
            'rating': feature.average_rating(),
            'review_count': feature.reviews.count(),
        }, status=status.HTTP_200_OK)


def conversation_data(conversation, current_user):
    is_professional = conversation.professional.email.casefold() == current_user.email.casefold()
    last_message = conversation.messages.order_by("-sent_at").first()
    unread_count = conversation.messages.filter(
        read_at__isnull=True
    ).exclude(sender=current_user).count()
    return {
        "id": conversation.id,
        "professional_id": conversation.professional_id,
        "professional_name": conversation.professional.name,
        "client_name": conversation.client.full_name,
        "other_name": conversation.client.full_name if is_professional else conversation.professional.name,
        "is_professional": is_professional,
        "unread_count": unread_count,
        "last_message": {
            "body": last_message.body,
            "sent_at": last_message.sent_at.isoformat(),
        } if last_message else None,
    }


def message_data(message):
    return {
        "id": message.id,
        "body": message.body,
        "sender_id": message.sender_id,
        "sender_name": message.sender.full_name,
        "sent_at": message.sent_at.isoformat(),
        "read_at": message.read_at.isoformat() if message.read_at else None,
    }


def broadcast_message(conversation, message):
    try:
        channel_layer = get_channel_layer()

        if channel_layer is None:
            return

        async_to_sync(channel_layer.group_send)(
            f"conversation_{conversation.id}",
            {
                "type": "chat.message",
                "message": message_data(message),
            },
        )
    except Exception:
        import logging
        logging.getLogger(__name__).exception(
            "Message saved, but live notification failed."
        )

class ConversationListView(APIView):
    renderer_classes = [AccountErrorRenderer]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        conversations = Conversation.objects.filter(
            Q(client=request.user) | Q(professional__email__iexact=request.user.email)
        ).select_related("professional", "client").distinct()
        return Response([
            conversation_data(conversation, request.user)
            for conversation in conversations
        ])

    def post(self, request):
        professional_id = request.data.get("professional_id")
        if not professional_id:
            return Response(
                {"professional_id": ["This field is required."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        professional = get_object_or_404(Features, pk=professional_id)
        if professional.email.lower() == request.user.email.lower():
            return Response(
                {"detail": "You cannot start a conversation with your own profile."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        conversation, created = Conversation.objects.get_or_create(
            professional=professional,
            client=request.user,
        )
        return Response(
            conversation_data(conversation, request.user),
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class ConversationMessagesView(APIView):
    renderer_classes = [AccountErrorRenderer]
    permission_classes = [IsAuthenticated]

    def get_conversation(self, request, conversation_id):
        return get_object_or_404(
            Conversation.objects.select_related("professional", "client"),
            Q(pk=conversation_id)
            & (Q(client=request.user) | Q(professional__email__iexact=request.user.email)),
        )

    def get(self, request, conversation_id):
        conversation = self.get_conversation(request, conversation_id)
        conversation.messages.filter(
            read_at__isnull=True
        ).exclude(sender=request.user).update(read_at=timezone.now())
        messages = conversation.messages.select_related("sender").all()
        return Response({
            "conversation": conversation_data(conversation, request.user),
            "messages": [message_data(message) for message in messages],
        })

    def post(self, request, conversation_id):
        conversation = self.get_conversation(request, conversation_id)

        serializer = MessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            message = Message.objects.create(
                conversation=conversation,
                sender=request.user,
                body=serializer.validated_data["body"],
            )

            Conversation.objects.filter(pk=conversation.pk).update(
                updated_at=timezone.now()
            )

            message_data_response = message_data(message)

            transaction.on_commit(
                lambda: broadcast_message(conversation, message)
            )

        return Response(
            message_data_response,
            status=status.HTTP_201_CREATED,
        )