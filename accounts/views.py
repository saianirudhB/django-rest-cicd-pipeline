from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.serializers import RegisterSerializer, UserSerializer


class RegisterView(generics.CreateAPIView):
    """
    POST /api/auth/register/

    Public endpoint. Creates a new user account. Does not log the user
    in automatically -- clients should follow up with a call to
    /api/auth/login/ to obtain a JWT access/refresh pair.
    """

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class MeView(APIView):
    """
    GET /api/auth/me/

    Returns the profile of the currently authenticated user. Useful for
    clients to verify a token is valid and see who it belongs to.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)
