# users/views.py
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema

from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from .serializers import LoginSerializer

class LoginView(APIView):

    @swagger_auto_schema(
        operation_description="用户登录",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['school_id', 'password'],
            properties={
                'school_id': openapi.Schema(type=openapi.TYPE_STRING, description='学号/工号'),
                'password': openapi.Schema(type=openapi.TYPE_STRING, description='密码', format='password'),
            }
        ),
        responses={
            200: openapi.Response('登录成功', openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'token': openapi.Schema(type=openapi.TYPE_STRING),
                    'user_id': openapi.Schema(type=openapi.TYPE_STRING, format='uuid'),
                    'school_id': openapi.Schema(type=openapi.TYPE_STRING),
                    'name': openapi.Schema(type=openapi.TYPE_STRING),
                    'user_type': openapi.Schema(type=openapi.TYPE_STRING),
                    'college': openapi.Schema(type=openapi.TYPE_STRING),
                    'is_student': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                    'is_teacher': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                    'is_admin': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                }
            )),
            400: openapi.Response('参数错误'),
            401: openapi.Response('认证失败')
        }
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            token, created = Token.objects.get_or_create(user=user)
            return Response({
                'token': token.key,
                'user_id': user.id,
                'school_id': user.school_id,
                'name': user.name,
                'user_type': user.user_type,
                'college': user.college,
                'is_student': user.is_student,
                'is_teacher': user.is_teacher,
                'is_admin': user.is_admin
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


