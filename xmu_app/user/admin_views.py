# user/views.py
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db.models import Q, Count
from .models import User
from .serializers import *
from django.contrib.auth import get_user_model

from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

class UserManagementViewSet(viewsets.ViewSet):
    """用户管理视图集"""
    permission_classes = [IsAuthenticated]

    def check_admin_permission(self, user):
        """检查管理员权限"""
        if not hasattr(user, 'user_type') or user.user_type != 'admin':
            return False, "只有管理员可以进行此操作"
        return True, "有管理员权限"

    @swagger_auto_schema(
        operation_description="获取用户列表",
        manual_parameters=[
            openapi.Parameter('type', openapi.IN_QUERY, description="用户类型", type=openapi.TYPE_STRING,
                              enum=['student', 'teacher', 'admin']),
            openapi.Parameter('college', openapi.IN_QUERY, description="学院", type=openapi.TYPE_STRING),
            openapi.Parameter('search', openapi.IN_QUERY, description="搜索关键词", type=openapi.TYPE_STRING),
            openapi.Parameter('page', openapi.IN_QUERY, description="页码", type=openapi.TYPE_INTEGER),
            openapi.Parameter('page_size', openapi.IN_QUERY, description="每页数量", type=openapi.TYPE_INTEGER),
        ],
        responses={
            200: openapi.Response('成功', UserSerializer(many=True)),
            403: openapi.Response('权限不足')
        }
    )
    def list(self, request):
        """获取用户列表"""
        # 权限检查
        has_permission, message = self.check_admin_permission(request.user)
        if not has_permission:
            return Response(
                {"success": False, "error": message},
                status=status.HTTP_403_FORBIDDEN
            )

        # 获取查询参数
        user_type = request.query_params.get('type', 'all')
        college = request.query_params.get('college', '')
        search = request.query_params.get('search', '')
        page = int(request.query_params.get('page', 1))
        page_size = min(int(request.query_params.get('page_size', 20)), 100)

        # 构建查询集
        queryset = User.objects.all()

        # 按用户类型过滤
        if user_type != 'all':
            queryset = queryset.filter(user_type=user_type)

        # 按学院过滤
        if college:
            queryset = queryset.filter(college=college)

        # 搜索
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(school_id__icontains=search) |
                Q(college__icontains=search) |
                Q(major__icontains=search)
            )

        # 排序和分页
        total_count = queryset.count()
        users = queryset.order_by('user_type', 'school_id')[
            (page - 1) * page_size: page * page_size
        ]

        serializer = UserSerializer(users, many=True)

        return Response({
            "success": True,
            "data": {
                "users": serializer.data,
                "pagination": {
                    "page": page,
                    "page_size": page_size,
                    "total_count": total_count,
                    "total_pages": (total_count + page_size - 1) // page_size
                }
            }
        })

    @swagger_auto_schema(
        operation_description="创建用户",
        request_body=UserCreateSerializer,
        responses={
            201: openapi.Response('创建成功', UserSerializer),
            400: openapi.Response('参数错误'),
            403: openapi.Response('权限不足')
        }
    )
    def create(self, request):
        """创建用户"""
        # 权限检查
        has_permission, message = self.check_admin_permission(request.user)
        if not has_permission:
            return Response(
                {"success": False, "error": message},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = UserCreateSerializer(data=request.data)

        if serializer.is_valid():
            user = serializer.save()
            response_serializer = UserSerializer(user)
            return Response({
                "success": True,
                "data": response_serializer.data,
                "message": "用户创建成功"
            }, status=status.HTTP_201_CREATED)

        return Response({
            "success": False,
            "error": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        operation_description="获取用户详情",
        responses={
            200: openapi.Response('成功', UserSerializer),
            404: openapi.Response('用户不存在'),
            403: openapi.Response('权限不足')
        }
    )
    def retrieve(self, request, pk=None):
        """获取用户详情"""
        # 权限检查
        has_permission, message = self.check_admin_permission(request.user)
        if not has_permission:
            return Response(
                {"success": False, "error": message},
                status=status.HTTP_403_FORBIDDEN
            )

        user = get_object_or_404(User, pk=pk)
        serializer = UserSerializer(user)

        return Response({
            "success": True,
            "data": serializer.data
        })

    def update(self, request, pk=None):
        """更新用户信息"""
        # 权限检查
        has_permission, message = self.check_admin_permission(request.user)
        if not has_permission:
            return Response(
                {"success": False, "error": message},
                status=status.HTTP_403_FORBIDDEN
            )

        user = get_object_or_404(User, pk=pk)
        serializer = UserUpdateSerializer(user, data=request.data, partial=True)

        if serializer.is_valid():
            serializer.save()
            return Response({
                "success": True,
                "data": serializer.data,
                "message": "用户信息更新成功"
            })

        return Response({
            "success": False,
            "error": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, pk=None):
        """删除用户"""
        # 权限检查
        has_permission, message = self.check_admin_permission(request.user)
        if not has_permission:
            return Response(
                {"success": False, "error": message},
                status=status.HTTP_403_FORBIDDEN
            )

        user = get_object_or_404(User, pk=pk)

        # 防止删除自己
        if user == request.user:
            return Response({
                "success": False,
                "error": "不能删除自己的账户"
            }, status=status.HTTP_400_BAD_REQUEST)

        user.delete()

        return Response({
            "success": True,
            "message": "用户删除成功"
        }, status=status.HTTP_204_NO_CONTENT)

    @swagger_auto_schema(
        operation_description="批量创建用户",
        request_body=BulkUserCreateSerializer,
        responses={
            200: openapi.Response('批量创建结果'),
            400: openapi.Response('参数错误'),
            403: openapi.Response('权限不足')
        }
    )
    @action(detail=False, methods=['post'])
    def bulk_create(self, request):
        """批量创建用户"""
        # 权限检查
        has_permission, message = self.check_admin_permission(request.user)
        if not has_permission:
            return Response(
                {"success": False, "error": message},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = BulkUserCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response({
                "success": False,
                "error": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        created_users = []
        failed_users = []

        for user_data in serializer.validated_data['users']:
            try:
                # 设置默认密码
                user_data['password'] = '123456'  # 默认密码
                user_data['password_confirm'] = '123456'

                user_serializer = UserCreateSerializer(data=user_data)
                if user_serializer.is_valid():
                    user = user_serializer.save()
                    created_users.append({
                        'school_id': user.school_id,
                        'name': user.name,
                        'user_type': user.user_type
                    })
                else:
                    failed_users.append({
                        'school_id': user_data.get('school_id'),
                        'error': user_serializer.errors
                    })
            except Exception as e:
                failed_users.append({
                    'school_id': user_data.get('school_id'),
                    'error': str(e)
                })

        return Response({
            "success": True,
            "message": f"批量创建完成，成功：{len(created_users)}个，失败：{len(failed_users)}个",
            "data": {
                "created_users": created_users,
                "failed_users": failed_users
            }
        })

    @action(detail=True, methods=['post'])
    def reset_password(self, request, pk=None):
        """重置用户密码"""
        # 权限检查
        has_permission, message = self.check_admin_permission(request.user)
        if not has_permission:
            return Response(
                {"success": False, "error": message},
                status=status.HTTP_403_FORBIDDEN
            )

        user = get_object_or_404(User, pk=pk)
        serializer = PasswordResetSerializer(data=request.data)

        if not serializer.is_valid():
            return Response({
                "success": False,
                "error": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(serializer.validated_data['new_password'])
        user.save()

        return Response({
            "success": True,
            "message": "密码重置成功"
        })

    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """用户统计信息"""
        # 权限检查
        has_permission, message = self.check_admin_permission(request.user)
        if not has_permission:
            return Response(
                {"success": False, "error": message},
                status=status.HTTP_403_FORBIDDEN
            )

        total_users = User.objects.count()
        students_count = User.objects.filter(user_type='student').count()
        teachers_count = User.objects.filter(user_type='teacher').count()
        admins_count = User.objects.filter(user_type='admin').count()

        # 按学院统计
        college_stats = User.objects.values('college').annotate(
            total=Count('id'),
            students=Count('id', filter=Q(user_type='student')),
            teachers=Count('id', filter=Q(user_type='teacher')),
            admins=Count('id', filter=Q(user_type='admin'))
        )

        # 活跃用户统计（最近30天有登录的）
        from django.utils import timezone
        from datetime import timedelta
        active_threshold = timezone.now() - timedelta(days=30)
        active_users = User.objects.filter(last_login__gte=active_threshold).count()

        return Response({
            "success": True,
            "data": {
                "total_users": total_users,
                "user_type_stats": {
                    "students": students_count,
                    "teachers": teachers_count,
                    "admins": admins_count
                },
                "active_users": active_users,
                "college_stats": list(college_stats)
            }
        })

    @action(detail=False, methods=['get'])
    def search(self, request):
        """搜索用户"""
        # 权限检查
        has_permission, message = self.check_admin_permission(request.user)
        if not has_permission:
            return Response(
                {"success": False, "error": message},
                status=status.HTTP_403_FORBIDDEN
            )

        keyword = request.query_params.get('keyword', '')
        if not keyword:
            return Response({
                "success": False,
                "error": "请输入搜索关键词"
            }, status=status.HTTP_400_BAD_REQUEST)

        users = User.objects.filter(
            Q(name__icontains=keyword) |
            Q(school_id__icontains=keyword) |
            Q(college__icontains=keyword) |
            Q(major__icontains=keyword)
        )[:50]  # 限制返回数量

        serializer = UserSerializer(users, many=True)

        return Response({
            "success": True,
            "data": {
                "users": serializer.data,
                "total": users.count()
            }
        })