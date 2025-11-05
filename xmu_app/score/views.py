from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Avg, Max, Min, Count, Q
from django.shortcuts import get_object_or_404
from .models import AcademicPerformance
from .serializers import (
    AcademicPerformanceDetailSerializer,
    AcademicPerformanceListSerializer,
    PerformanceStatsSerializer
)
from user.models import User


class StudentPerformanceViewSet(viewsets.ViewSet):
    """学生成绩查询接口"""
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['get'])
    def my_performance(self, request):
        """获取当前学生的个人成绩"""
        user = request.user

        # 检查用户类型
        if not hasattr(user, 'user_type') or user.user_type != 'student':
            return Response(
                {"error": "只有学生可以查看个人成绩"},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            performance = AcademicPerformance.objects.get(user=user)
            serializer = AcademicPerformanceDetailSerializer(performance)
            return Response(serializer.data)
        except AcademicPerformance.DoesNotExist:
            return Response(
                {"error": "未找到学业成绩记录"},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=False, methods=['get'])
    def by_student_id(self, request):
        """根据学号查询学生成绩（教师/管理员）"""
        student_id = request.query_params.get('student_id')

        if not student_id:
            return Response(
                {"error": "请提供学号"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 权限检查
        user = request.user
        if not hasattr(user, 'user_type') or user.user_type not in ['teacher', 'admin']:
            return Response(
                {"error": "无权访问其他学生成绩"},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            student = User.objects.get(school_id=student_id, user_type='student')
            performance = AcademicPerformance.objects.get(user=student)
            serializer = AcademicPerformanceDetailSerializer(performance)
            return Response(serializer.data)
        except User.DoesNotExist:
            return Response(
                {"error": "学生不存在"},
                status=status.HTTP_404_NOT_FOUND
            )
        except AcademicPerformance.DoesNotExist:
            return Response(
                {"error": "该学生暂无学业成绩记录"},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=False, methods=['get'])
    def list_all(self, request):
        """获取所有学生成绩列表（教师/管理员）"""
        user = request.user

        # 权限检查
        if not hasattr(user, 'user_type') or user.user_type not in ['teacher', 'admin']:
            return Response(
                {"error": "无权访问学生成绩列表"},
                status=status.HTTP_403_FORBIDDEN
            )

        # 获取查询参数
        college = request.query_params.get('college')
        major = request.query_params.get('major')
        grade = request.query_params.get('grade')
        ranking_dimension = request.query_params.get('ranking_dimension')

        # 构建查询条件
        queryset = AcademicPerformance.objects.filter(user__user_type='student')

        if college:
            queryset = queryset.filter(user__college=college)
        if major:
            queryset = queryset.filter(user__major=major)
        if grade:
            queryset = queryset.filter(user__grade=grade)
        if ranking_dimension:
            queryset = queryset.filter(ranking_dimension=ranking_dimension)

        # 排序
        sort_by = request.query_params.get('sort_by', 'gpa_ranking')
        sort_order = request.query_params.get('sort_order', 'asc')

        # 可排序的字段白名单（防止SQL注入）
        allowed_sort_fields = {
            'gpa', 'weighted_score', 'gpa_ranking',
            'total_comprehensive_score', 'academic_score',
            'user__school_id', 'user__name'
        }

        if sort_by not in allowed_sort_fields:
            sort_by = 'gpa_ranking'  # 如果字段不在白名单，使用默认

        if sort_order == 'desc':
            sort_by = f'-{sort_by}'

        queryset = queryset.order_by(sort_by)

        # 分页 - 使用 DRF 的分页器
        paginator = PageNumberPagination()
        paginator.page_size = request.query_params.get('page_size', 20)  # 默认20条

        page = paginator.paginate_queryset(queryset, request)

        if page is not None:
            serializer = AcademicPerformanceListSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)

        # 如果没有分页，返回所有数据
        serializer = AcademicPerformanceListSerializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """获取成绩统计信息（教师/管理员）"""
        user = request.user

        # 权限检查
        if not hasattr(user, 'user_type') or user.user_type not in ['teacher', 'admin']:
            return Response(
                {"error": "无权查看统计信息"},
                status=status.HTTP_403_FORBIDDEN
            )

        # 获取查询参数
        college = request.query_params.get('college')
        major = request.query_params.get('major')
        grade = request.query_params.get('grade')

        # 构建查询条件
        queryset = AcademicPerformance.objects.filter(user__user_type='student')

        if college:
            queryset = queryset.filter(user__college=college)
        if major:
            queryset = queryset.filter(user__major=major)
        if grade:
            queryset = queryset.filter(user__grade=grade)

        # 计算统计信息
        stats = queryset.aggregate(
            avg_gpa=Avg('gpa'),
            max_gpa=Max('gpa'),
            min_gpa=Min('gpa'),
            avg_total_score=Avg('total_comprehensive_score'),
            total_students=Count('id')
        )

        # 排名分布
        ranking_distribution = {}
        for performance in queryset:
            rank_range = f"{(performance.gpa_ranking - 1) // 10 * 10 + 1}-{(performance.gpa_ranking - 1) // 10 * 10 + 10}"
            ranking_distribution[rank_range] = ranking_distribution.get(rank_range, 0) + 1

        stats['ranking_distribution'] = ranking_distribution

        serializer = PerformanceStatsSerializer(stats)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def ranking(self, request):
        """获取排名信息"""
        user = request.user

        if not hasattr(user, 'user_type') or user.user_type != 'student':
            return Response(
                {"error": "只有学生可以查看排名"},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            my_performance = AcademicPerformance.objects.get(user=user)

            # 获取同维度下的所有排名
            same_dimension_performances = AcademicPerformance.objects.filter(
                ranking_dimension=my_performance.ranking_dimension
            ).order_by('gpa_ranking')

            # 构建排名列表
            ranking_list = []
            for idx, performance in enumerate(same_dimension_performances, 1):
                ranking_list.append({
                    'rank': idx,
                    'student_name': performance.user.name,
                    'student_id': performance.user.school_id,
                    'gpa': float(performance.gpa),
                    'total_score': float(performance.total_comprehensive_score),
                    'is_me': performance.user == user
                })

            return Response({
                'my_ranking': my_performance.gpa_ranking,
                'ranking_dimension': my_performance.ranking_dimension,
                'total_students': len(ranking_list),
                'ranking_list': ranking_list
            })

        except AcademicPerformance.DoesNotExist:
            return Response(
                {"error": "未找到学业成绩记录"},
                status=status.HTTP_404_NOT_FOUND
            )


