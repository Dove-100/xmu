# application/views.py
from datetime import timedelta
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db.models import Count, Q
from .models import Application
from .serializers import *
from django.contrib.auth import get_user_model

from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

User = get_user_model()




class ApplicationViewSet(viewsets.ViewSet):
    """统一申请视图集"""
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_description="获取申请列表",
        manual_parameters=[
            openapi.Parameter('type', openapi.IN_QUERY, description="申请类型", type=openapi.TYPE_STRING),
            openapi.Parameter('status', openapi.IN_QUERY, description="审核状态", type=openapi.TYPE_STRING),
            openapi.Parameter('page', openapi.IN_QUERY, description="页码", type=openapi.TYPE_INTEGER),
            openapi.Parameter('page_size', openapi.IN_QUERY, description="每页数量", type=openapi.TYPE_INTEGER),
        ],
        responses={
            200: openapi.Response('成功', ApplicationSerializer(many=True)),
            403: openapi.Response('权限不足')
        }
    )
    def list(self, request):
        """获取申请列表"""
        user = request.user
        application_type = request.query_params.get('type', 'all')
        review_status = request.query_params.get('status', 'all')

        # 构建基础查询集
        if hasattr(user, 'user_type') and user.user_type == 'student':
            queryset = Application.objects.filter(user=user)
        elif hasattr(user, 'user_type') and user.user_type in ['teacher', 'admin']:
            queryset = Application.objects.all()
        else:
            queryset = Application.objects.none()

        # 按类型过滤
        if application_type != 'all':
            queryset = queryset.filter(application_type=application_type)

        # 按状态过滤
        if review_status != 'all':
            queryset = queryset.filter(review_status=review_status)

        # 排序
        queryset = queryset.order_by('-created_at')


        serializer = ApplicationSerializer(queryset, many=True)
        return Response({
            "success": True,
            "data": serializer.data,
            "total": queryset.count()
        })

    @swagger_auto_schema(
        operation_description="创建申请",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'application_type': openapi.Schema(type=openapi.TYPE_STRING, description='申请类型'),
                'title': openapi.Schema(type=openapi.TYPE_STRING, description='标题'),
                'description': openapi.Schema(type=openapi.TYPE_STRING, description='描述'),
                # ... 其他字段 ...
            }
        ),
        responses={
            201: openapi.Response('创建成功', ApplicationSerializer),
            400: openapi.Response('参数错误'),
            403: openapi.Response('权限不足')
        }
    )
    def create(self, request):
        """提交申请"""
        user = request.user

        if not hasattr(user, 'user_type') or user.user_type != 'student':
            return Response(
                {"error": "只有学生可以提交申请"},
                status=status.HTTP_403_FORBIDDEN
            )

        # 根据申请类型选择对应的创建序列化器
        application_type = request.data.get('application_type')
        serializer_class = self.get_create_serializer_class(application_type)

        if not serializer_class:
            return Response({
                "success": False,
                "error": "无效的申请类型"
            }, status=status.HTTP_400_BAD_REQUEST)

        serializer = serializer_class(
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():
            application = serializer.save(user=user)
            response_serializer = ApplicationSerializer(application)
            return Response({
                "success": True,
                "data": response_serializer.data,
                "message": f"{application.get_application_type_display()}申请提交成功"
            }, status=status.HTTP_201_CREATED)

        return Response({
            "success": False,
            "error": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    def retrieve(self, request, pk=None):
        """获取申请详情"""
        user = request.user

        pk = request.query_params.get('pk')
        if not pk:
            return Response({
                "success": False,
                "error": "缺少pk参数"
            }, status=status.HTTP_400_BAD_REQUEST)

        application = get_object_or_404(Application, pk=pk)

        # 权限检查：学生只能查看自己的申请，教师和管理员可以查看所有
        if (hasattr(user, 'user_type') and user.user_type == 'student' and
                application.user != user):
            return Response({"error": "无权访问"}, status=status.HTTP_403_FORBIDDEN)

        serializer = ApplicationSerializer(application)
        return Response({
            "success": True,
            "data": serializer.data
        })

    def update(self, request, pk=None):
        """更新申请（仅限待审核状态）"""
        user = request.user

        if not hasattr(user, 'user_type') or user.user_type != 'student':
            return Response(
                {"error": "只有学生可以更新申请"},
                status=status.HTTP_403_FORBIDDEN
            )

        application = get_object_or_404(Application.objects.filter(user=user), pk=pk)

        if application.review_status != 'pending':
            return Response({
                "error": "当前状态的申请不可编辑"
            }, status=status.HTTP_400_BAD_REQUEST)

        # 根据申请类型选择对应的创建序列化器
        serializer_class = self.get_create_serializer_class(application.application_type)

        serializer = serializer_class(
            application,
            data=request.data,
            partial=True,
            context={'request': request}
        )

        if serializer.is_valid():
            serializer.save()
            response_serializer = ApplicationSerializer(application)
            return Response({
                "success": True,
                "data": response_serializer.data,
                "message": "申请更新成功"
            })

        return Response({
            "success": False,
            "error": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, pk=None):
        """删除申请（仅限待审核状态）"""
        user = request.user

        if not hasattr(user, 'user_type') or user.user_type != 'student':
            return Response(
                {"error": "只有学生可以删除申请"},
                status=status.HTTP_403_FORBIDDEN
            )

        application = get_object_or_404(Application.objects.filter(user=user), pk=pk)

        if application.review_status != 'pending':
            return Response({
                "error": "当前状态的申请不可删除"
            }, status=status.HTTP_400_BAD_REQUEST)

        application.delete()
        return Response({
            "success": True,
            "message": "申请删除成功"
        }, status=status.HTTP_204_NO_CONTENT)

    def get_create_serializer_class(self, application_type):
        """根据申请类型获取对应的创建序列化器"""
        serializer_map = {
            'english_cet4': EnglishScoreCreateSerializer,
            'english_cet6': EnglishScoreCreateSerializer,
            'academic_paper': AcademicPaperCreateSerializer,
            'patent_work': PatentWorkCreateSerializer,
            'academic_competition': AcademicCompetitionCreateSerializer,
            'innovation_project': InnovationProjectCreateSerializer,
            'ccf_csp': CCFCSPCreateSerializer,
            'international_internship': InternationalInternshipCreateSerializer,
            'military_service': MilitaryServiceCreateSerializer,
            'volunteer_service': VolunteerServiceCreateSerializer,
            'honorary_title': HonoraryTitleCreateSerializer,
            'social_work': SocialWorkCreateSerializer,
            'sports_competition': SportsCompetitionCreateSerializer,
        }
        return serializer_map.get(application_type, ApplicationCreateSerializer)

    @action(detail=False, methods=['get'])
    def types(self, request):
        """获取所有申请类型"""
        return Response({
            "success": True,
            "data": Application.APPLICATION_TYPES
        })

    @action(detail=False, methods=['get'])
    def categories(self, request):
        """获取申请分类"""
        categories = {
            'english': {
                'name': '英语成绩',
                'types': ['english_cet4', 'english_cet6']
            },
            'academic': {
                'name': '学术专长',
                'types': [
                    'academic_paper', 'patent_work', 'academic_competition',
                    'innovation_project', 'ccf_csp'
                ]
            },
            'comprehensive': {
                'name': '综合表现',
                'types': [
                    'international_internship', 'military_service', 'volunteer_service',
                    'honorary_title', 'social_work', 'sports_competition'
                ]
            }
        }
        return Response({
            "success": True,
            "data": categories
        })


class ApplicationSummaryViewSet(viewsets.ViewSet):
    """申请汇总视图集"""
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['get'])
    def my_applications(self, request):
        """获取当前用户的所有申请汇总"""
        user = request.user

        if not hasattr(user, 'user_type') or user.user_type != 'student':
            return Response(
                {"error": "只有学生可以查看申请汇总"},
                status=status.HTTP_403_FORBIDDEN
            )

        # 获取用户的所有申请数据
        applications = Application.objects.filter(user=user)

        # 按类型分组
        by_type = {}
        for app_type, display_name in Application.APPLICATION_TYPES:
            by_type[app_type] = {
                'display_name': display_name,
                'applications': ApplicationSerializer(
                    applications.filter(application_type=app_type),
                    many=True
                ).data,
                'count': applications.filter(application_type=app_type).count()
            }

        # 按类别分组
        by_category = {
            'english': {
                'name': '英语成绩',
                'applications': ApplicationSerializer(
                    applications.filter(application_type__in=['english_cet4', 'english_cet6']),
                    many=True
                ).data,
                'count': applications.filter(application_type__in=['english_cet4', 'english_cet6']).count()
            },
            'academic': {
                'name': '学术专长',
                'applications': ApplicationSerializer(
                    applications.filter(application_type__in=[
                        'academic_paper', 'patent_work', 'academic_competition',
                        'innovation_project', 'ccf_csp'
                    ]),
                    many=True
                ).data,
                'count': applications.filter(application_type__in=[
                    'academic_paper', 'patent_work', 'academic_competition',
                    'innovation_project', 'ccf_csp'
                ]).count()
            },
            'comprehensive': {
                'name': '综合表现',
                'applications': ApplicationSerializer(
                    applications.filter(application_type__in=[
                        'international_internship', 'military_service', 'volunteer_service',
                        'honorary_title', 'social_work', 'sports_competition'
                    ]),
                    many=True
                ).data,
                'count': applications.filter(application_type__in=[
                    'international_internship', 'military_service', 'volunteer_service',
                    'honorary_title', 'social_work', 'sports_competition'
                ]).count()
            }
        }

        return Response({
            "success": True,
            "data": {
                'by_type': by_type,
                'by_category': by_category,
                'total_count': applications.count()
            }
        })

    @action(detail=False, methods=['get'])
    def application_stats(self, request):
        """获取申请统计信息"""
        user = request.user

        if not hasattr(user, 'user_type') or user.user_type != 'student':
            return Response(
                {"error": "只有学生可以查看申请统计"},
                status=status.HTTP_403_FORBIDDEN
            )

        applications = Application.objects.filter(user=user)

        # 基础统计
        total_count = applications.count()
        pending_count = applications.filter(review_status='pending').count()
        approved_count = applications.filter(review_status='approved').count()
        rejected_count = applications.filter(review_status__in=['first_rejected', 'rejected']).count()

        # 按类型统计
        type_stats = {}
        for app_type, display_name in Application.APPLICATION_TYPES:
            type_apps = applications.filter(application_type=app_type)
            type_stats[app_type] = {
                'display_name': display_name,
                'total': type_apps.count(),
                'pending': type_apps.filter(review_status='pending').count(),
                'approved': type_apps.filter(review_status='approved').count(),
                'rejected': type_apps.filter(review_status__in=['first_rejected', 'rejected']).count(),
            }

        # 按类别统计
        category_stats = {
            'english': {
                'name': '英语成绩',
                'total': applications.filter(application_type__in=['english_cet4', 'english_cet6']).count(),
                'pending': applications.filter(
                    application_type__in=['english_cet4', 'english_cet6'],
                    review_status='pending'
                ).count(),
                'approved': applications.filter(
                    application_type__in=['english_cet4', 'english_cet6'],
                    review_status='approved'
                ).count(),
            },
            'academic': {
                'name': '学术专长',
                'total': applications.filter(application_type__in=[
                    'academic_paper', 'patent_work', 'academic_competition',
                    'innovation_project', 'ccf_csp'
                ]).count(),
                'pending': applications.filter(
                    application_type__in=[
                        'academic_paper', 'patent_work', 'academic_competition',
                        'innovation_project', 'ccf_csp'
                    ],
                    review_status='pending'
                ).count(),
                'approved': applications.filter(
                    application_type__in=[
                        'academic_paper', 'patent_work', 'academic_competition',
                        'innovation_project', 'ccf_csp'
                    ],
                    review_status='approved'
                ).count(),
            },
            'comprehensive': {
                'name': '综合表现',
                'total': applications.filter(application_type__in=[
                    'international_internship', 'military_service', 'volunteer_service',
                    'honorary_title', 'social_work', 'sports_competition'
                ]).count(),
                'pending': applications.filter(
                    application_type__in=[
                        'international_internship', 'military_service', 'volunteer_service',
                        'honorary_title', 'social_work', 'sports_competition'
                    ],
                    review_status='pending'
                ).count(),
                'approved': applications.filter(
                    application_type__in=[
                        'international_internship', 'military_service', 'volunteer_service',
                        'honorary_title', 'social_work', 'sports_competition'
                    ],
                    review_status='approved'
                ).count(),
            }
        }

        return Response({
            "success": True,
            "data": {
                "total_count": total_count,
                "pending_count": pending_count,
                "approved_count": approved_count,
                "rejected_count": rejected_count,
                "type_stats": type_stats,
                "category_stats": category_stats
            }
        })


class ReviewViewSet(viewsets.ViewSet):
    """审核功能视图集"""
    permission_classes = [IsAuthenticated]

    def check_reviewer_permission(self, user):
        """检查审核权限"""
        if not hasattr(user, 'user_type') or user.user_type not in ['teacher', 'admin']:
            return False, "只有教师和管理员可以进行审核"
        return True, "有审核权限"

    @action(detail=False, methods=['post'], url_path='first-review/(?P<pk>[^/.]+)')
    def first_review(self, request, pk):
        """一审操作"""
        # 权限检查
        has_permission, message = self.check_reviewer_permission(request.user)
        if not has_permission:
            return Response(
                {"success": False, "error": message},
                status=status.HTTP_403_FORBIDDEN
            )

        # 获取申请对象
        application = get_object_or_404(Application, pk=pk)

        # 验证请求数据
        serializer = FirstReviewActionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                "success": False,
                "error": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        # 执行一审
        success, message = application.perform_first_review(
            reviewer=request.user,
            result=serializer.validated_data['result'],
            review_comment=serializer.validated_data.get('first_review_comment', '')
        )

        if success:
            response_serializer = ApplicationSerializer(application)
            return Response({
                "success": True,
                "message": message,
                "data": response_serializer.data
            })
        else:
            return Response({
                "success": False,
                "error": message
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], url_path='second-review/(?P<pk>[^/.]+)')
    def second_review(self, request, pk):
        """二审操作"""
        # 权限检查
        has_permission, message = self.check_reviewer_permission(request.user)
        if not has_permission:
            return Response(
                {"success": False, "error": message},
                status=status.HTTP_403_FORBIDDEN
            )

        # 获取申请对象
        application = get_object_or_404(Application, pk=pk)

        # 验证请求数据
        serializer = SecondReviewActionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                "success": False,
                "error": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        # 执行二审
        success, message = application.perform_second_review(
            reviewer=request.user,
            result=serializer.validated_data['result'],
            review_comment=serializer.validated_data.get('second_review_comment', ''),
            bonus_points=serializer.validated_data.get('bonus_points')
        )

        if success:
            response_serializer = ApplicationSerializer(application)
            return Response({
                "success": True,
                "message": message,
                "data": response_serializer.data
            })
        else:
            return Response({
                "success": False,
                "error": message
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], url_path='batch-first-review')
    def batch_first_review(self, request):
        """批量一审操作"""
        # 权限检查
        has_permission, message = self.check_reviewer_permission(request.user)
        if not has_permission:
            return Response(
                {"success": False, "error": message},
                status=status.HTTP_403_FORBIDDEN
            )

        # 验证请求数据
        serializer = BatchFirstReviewSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                "success": False,
                "error": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        application_ids = serializer.validated_data['application_ids']
        result = serializer.validated_data['result']
        review_comment = serializer.validated_data.get('first_review_comment', '')

        # 批量处理申请
        success_count = 0
        failed_count = 0
        failed_details = []

        for app_id in application_ids:
            try:
                application = Application.objects.get(pk=app_id)
                if application.review_status in ['pending', 'first_reviewing']:
                    success, message = application.perform_first_review(
                        reviewer=request.user,
                        result=result,
                        review_comment=review_comment
                    )
                    if success:
                        success_count += 1
                    else:
                        failed_count += 1
                        failed_details.append({
                            'application_id': str(app_id),
                            'error': message
                        })
                else:
                    failed_count += 1
                    failed_details.append({
                        'application_id': str(app_id),
                        'error': '当前状态无法进行一审'
                    })
            except Application.DoesNotExist:
                failed_count += 1
                failed_details.append({
                    'application_id': str(app_id),
                    'error': '申请不存在'
                })

        return Response({
            "success": True,
            "message": f"批量一审完成，成功：{success_count}个，失败：{failed_count}个",
            "data": {
                "success_count": success_count,
                "failed_count": failed_count,
                "failed_details": failed_details
            }
        })

    @action(detail=False, methods=['get'], url_path='pending-applications')
    def pending_applications(self, request):
        """获取待审核申请列表"""
        # 权限检查
        has_permission, message = self.check_reviewer_permission(request.user)
        if not has_permission:
            return Response(
                {"success": False, "error": message},
                status=status.HTTP_403_FORBIDDEN
            )

        # 获取查询参数
        application_type = request.query_params.get('type', 'all')
        review_stage = request.query_params.get('stage', 'all')
        college = request.query_params.get('college', '')
        page = int(request.query_params.get('page', 1))
        page_size = min(int(request.query_params.get('page_size', 20)), 100)

        # 构建查询集
        queryset = Application.objects.all()

        # 根据审核阶段过滤
        if review_stage == 'first_review':
            queryset = queryset.filter(review_status__in=['pending', 'first_reviewing'])
        elif review_stage == 'second_review':
            queryset = queryset.filter(review_status__in=['first_approved', 'second_reviewing'])
        else:
            queryset = queryset.filter(~Q(review_status__in=['approved', 'rejected']))

        # 根据申请类型过滤
        if application_type != 'all':
            queryset = queryset.filter(application_type=application_type)

        # 根据学院过滤
        if college:
            queryset = queryset.filter(user__college=college)

        # 排序和分页
        total_count = queryset.count()
        applications = queryset.order_by('created_at')[
            (page - 1) * page_size: page * page_size
        ]

        serializer = PendingReviewSerializer(applications, many=True)

        return Response({
            "success": True,
            "data": {
                "applications": serializer.data,
                "pagination": {
                    "page": page,
                    "page_size": page_size,
                    "total_count": total_count,
                    "total_pages": (total_count + page_size - 1) // page_size
                }
            }
        })

    @action(detail=False, methods=['get'], url_path='review-statistics')
    def review_statistics(self, request):
        """获取审核统计信息"""
        # 权限检查
        has_permission, message = self.check_reviewer_permission(request.user)
        if not has_permission:
            return Response(
                {"success": False, "error": message},
                status=status.HTTP_403_FORBIDDEN
            )

        # 时间范围（默认最近30天）
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)

        queryset = Application.objects.filter(created_at__gte=start_date)

        statistics = {
            'total_applications': queryset.count(),
            'pending_first_review': queryset.filter(review_status__in=['pending', 'first_reviewing']).count(),
            'pending_second_review': queryset.filter(review_status__in=['first_approved', 'second_reviewing']).count(),
            'approved_applications': queryset.filter(review_status='approved').count(),
            'rejected_applications': queryset.filter(review_status__in=['first_rejected', 'rejected']).count(),
            'by_type': {},
            'reviewer_stats': {}
        }

        # 统计各类型申请
        for app_type, display_name in Application.APPLICATION_TYPES:
            type_queryset = queryset.filter(application_type=app_type)

            statistics['by_type'][app_type] = {
                'display_name': display_name,
                'total': type_queryset.count(),
                'pending_first_review': type_queryset.filter(review_status__in=['pending', 'first_reviewing']).count(),
                'pending_second_review': type_queryset.filter(
                    review_status__in=['first_approved', 'second_reviewing']).count(),
                'approved': type_queryset.filter(review_status='approved').count(),
                'rejected': type_queryset.filter(review_status__in=['first_rejected', 'rejected']).count(),
            }

        # 统计审核员工作量
        reviewers = User.objects.filter(user_type__in=['teacher', 'admin'])
        for reviewer in reviewers:
            first_review_count = Application.objects.filter(
                first_reviewer=reviewer,
                first_reviewed_at__gte=start_date
            ).count()

            second_review_count = Application.objects.filter(
                second_reviewer=reviewer,
                second_reviewed_at__gte=start_date
            ).count()

            if first_review_count > 0 or second_review_count > 0:
                statistics['reviewer_stats'][reviewer.name or reviewer.username] = {
                    'first_review_count': first_review_count,
                    'second_review_count': second_review_count,
                    'total_review_count': first_review_count + second_review_count
                }

        return Response({
            "success": True,
            "data": statistics
        })

    @action(detail=False, methods=['get'], url_path='application-detail/(?P<pk>[^/.]+)')
    def application_detail(self, request, pk):
        """获取申请详情（审核用）"""
        # 权限检查
        has_permission, message = self.check_reviewer_permission(request.user)
        if not has_permission:
            return Response(
                {"success": False, "error": message},
                status=status.HTTP_403_FORBIDDEN
            )

        application = get_object_or_404(Application, pk=pk)
        serializer = ApplicationSerializer(application)

        return Response({
            "success": True,
            "data": serializer.data
        })

    @action(detail=False, methods=['get'], url_path='my-reviewed-applications')
    def my_reviewed_applications(self, request):
        """获取我审核过的申请"""
        # 权限检查
        has_permission, message = self.check_reviewer_permission(request.user)
        if not has_permission:
            return Response(
                {"success": False, "error": message},
                status=status.HTTP_403_FORBIDDEN
            )

        # 获取查询参数
        application_type = request.query_params.get('type', 'all')
        page = int(request.query_params.get('page', 1))
        page_size = min(int(request.query_params.get('page_size', 20)), 100)

        # 构建查询集
        queryset = Application.objects.filter(
            Q(first_reviewer=request.user) | Q(second_reviewer=request.user)
        )

        # 按类型过滤
        if application_type != 'all':
            queryset = queryset.filter(application_type=application_type)

        # 排序和分页
        total_count = queryset.count()
        applications = queryset.order_by('-first_reviewed_at', '-second_reviewed_at')[
            (page - 1) * page_size: page * page_size
        ]

        serializer = ReviewRecordSerializer(applications, many=True)

        return Response({
            "success": True,
            "data": {
                "applications": serializer.data,
                "pagination": {
                    "page": page,
                    "page_size": page_size,
                    "total_count": total_count,
                    "total_pages": (total_count + page_size - 1) // page_size
                }
            }
        })