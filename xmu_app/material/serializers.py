# application/serializers.py
from rest_framework import serializers
from .models import Application
from django.contrib.auth import get_user_model

User = get_user_model()


class ApplicationSerializer(serializers.ModelSerializer):
    """统一申请序列化器"""
    student_name = serializers.CharField(source='user.name', read_only=True)
    student_id = serializers.CharField(source='user.school_id', read_only=True)
    application_type_display = serializers.CharField(source='get_application_type_display', read_only=True)
    review_status_display = serializers.CharField(source='get_review_status_display', read_only=True)
    current_stage = serializers.SerializerMethodField()
    first_reviewer_name = serializers.CharField(source='first_reviewer.name', read_only=True)
    second_reviewer_name = serializers.CharField(source='second_reviewer.name', read_only=True)
    category_display = serializers.CharField(source='get_category_display', read_only=True)

    # 动态显示字段
    level_display = serializers.CharField(source='get_level_display', read_only=True)
    competition_level_display = serializers.CharField(source='get_competition_level_display', read_only=True)
    project_level_display = serializers.CharField(source='get_project_level_display', read_only=True)
    service_type_display = serializers.CharField(source='get_service_type_display', read_only=True)

    class Meta:
        model = Application
        fields = [
            # 基础信息
            'id', 'application_type', 'application_type_display', 'category_display',
            'title', 'description', 'user_explanation',
            # 学生信息
            'user', 'student_name', 'student_id',

            # 通用字段
            'level', 'level_display', 'working_hours', 'screenshot',

            # 英语成绩字段
            'exam_score', 'exam_date', 'meets_standard',

            # 学术专长字段
            'paper_doi', 'patent_number', 'patent_type', 'competition_level',
            'competition_level_display', 'competition_name', 'competition_specific_name',
            'project_name', 'project_level', 'project_level_display', 'project_duration',
            'ccf_score', 'certification_date',

            # 综合表现字段
            'organization_name', 'internship_duration', 'country',
            'service_start_date', 'service_end_date', 'military_unit',
            'service_type', 'service_type_display', 'activity_name', 'activity_date',
            'title_name', 'awarding_organization', 'awarding_date',
            'work_period', 'work_description', 'achievement',

            # 审核信息
            'review_status', 'review_status_display', 'current_stage',
            'first_reviewer', 'first_reviewer_name', 'first_review_comment', 'first_reviewed_at',
            'second_reviewer', 'second_reviewer_name', 'second_review_comment', 'second_reviewed_at',
            'result', 'bonus_points', 'college_opinion',

            # 时间戳
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'student_name', 'student_id', 'application_type_display', 'category_display',
            'review_status_display', 'current_stage', 'meets_standard',
            'first_reviewer', 'first_reviewer_name', 'first_reviewed_at',
            'second_reviewer', 'second_reviewer_name', 'second_reviewed_at',
            'result', 'bonus_points', 'college_opinion', 'created_at', 'updated_at'
        ]

    def get_current_stage(self, obj):
        return obj.get_current_review_stage()


class ApplicationCreateSerializer(serializers.ModelSerializer):
    """申请创建序列化器"""

    class Meta:
        model = Application
        fields = [
            'application_type', 'title', 'description', 'user_explanation', 'screenshot'
        ]

    def validate(self, data):
        request = self.context.get('request')
        if not request:
            raise serializers.ValidationError("请求上下文不存在")

        user = request.user
        application_type = data.get('application_type')

        # 检查重复申请
        existing = Application.objects.filter(
            user=user,
            application_type=application_type,
            review_status__in=['pending', 'first_approved', 'approved']
        )

        if self.instance:
            existing = existing.exclude(id=self.instance.id)

        if existing.exists():
            raise serializers.ValidationError(f"您已经提交过该类型的申请，请勿重复提交")

        # 根据申请类型验证必填字段
        self.validate_required_fields(data, application_type)

        return data

    # 在 ApplicationCreateSerializer 中修改 validate_required_fields 方法
    def validate_required_fields(self, data, application_type):
        """根据申请类型验证必填字段"""
        required_fields_map = {
            'english_cet4': ['exam_score', 'exam_date', 'screenshot'],
            'english_cet6': ['exam_score', 'exam_date', 'screenshot'],
            'academic_paper': ['paper_doi', 'screenshot'],
            'patent_work': ['patent_number', 'patent_type', 'screenshot'],
            'academic_competition': ['competition_level', 'competition_name', 'screenshot'],  # 添加 competition_name
            'innovation_project': ['project_name', 'project_level', 'screenshot'],
            'ccf_csp': ['ccf_score', 'certification_date', 'screenshot'],
            'international_internship': ['organization_name', 'internship_duration', 'screenshot'],
            'military_service': ['service_start_date', 'service_end_date', 'military_unit', 'screenshot'],
            'volunteer_service': ['activity_name', 'activity_date', 'screenshot'],
            'honorary_title': ['title_name', 'awarding_organization', 'awarding_date', 'screenshot'],  # 添加 title_name
            'social_work': ['organization', 'work_period', 'screenshot'],
            'sports_competition': ['competition_name', 'competition_date', 'achievement', 'screenshot'],  # 添加 competition_name
        }

        required_fields = required_fields_map.get(application_type, [])
        missing_fields = []

        for field in required_fields:
            if field not in data or not data.get(field):
                missing_fields.append(field)

        if missing_fields:
            field_names = ', '.join(missing_fields)
            raise serializers.ValidationError(f"以下字段为必填项: {field_names}")


class EnglishScoreCreateSerializer(ApplicationCreateSerializer):
    """英语成绩创建序列化器（特定字段验证）"""

    class Meta(ApplicationCreateSerializer.Meta):
        fields = ApplicationCreateSerializer.Meta.fields + [
            'exam_score', 'exam_date', 'screenshot'
        ]

    def validate_exam_score(self, value):
        if value < 0 or value > 710:
            raise serializers.ValidationError("考试成绩必须在0-710之间")
        return value


class AcademicPaperCreateSerializer(ApplicationCreateSerializer):
    """学术论文创建序列化器"""

    class Meta(ApplicationCreateSerializer.Meta):
        fields = ApplicationCreateSerializer.Meta.fields + [
            'paper_doi', 'screenshot'
        ]


class PatentWorkCreateSerializer(ApplicationCreateSerializer):
    """专利著作创建序列化器"""

    class Meta(ApplicationCreateSerializer.Meta):
        fields = ApplicationCreateSerializer.Meta.fields + [
            'patent_number', 'patent_type', 'screenshot'
        ]


class AcademicCompetitionCreateSerializer(ApplicationCreateSerializer):
    """学业竞赛创建序列化器"""

    class Meta(ApplicationCreateSerializer.Meta):
        fields = ApplicationCreateSerializer.Meta.fields + [
            'competition_level', 'competition_name', 'competition_specific_name', 'level', 'screenshot'
        ]


class InnovationProjectCreateSerializer(ApplicationCreateSerializer):
    """大创项目创建序列化器"""

    class Meta(ApplicationCreateSerializer.Meta):
        fields = ApplicationCreateSerializer.Meta.fields + [
            'project_name', 'project_level', 'project_duration', 'level', 'screenshot'
        ]


class CCFCSPCreateSerializer(ApplicationCreateSerializer):
    """CCF CSP创建序列化器"""

    class Meta(ApplicationCreateSerializer.Meta):
        fields = ApplicationCreateSerializer.Meta.fields + [
            'ccf_score', 'certification_date', 'screenshot'
        ]

    def validate_ccf_score(self, value):
        if value < 0 or value > 500:
            raise serializers.ValidationError("CCF CSP分数必须在0-500之间")
        return value


# 综合表现类申请的创建序列化器
class InternationalInternshipCreateSerializer(ApplicationCreateSerializer):
    class Meta(ApplicationCreateSerializer.Meta):
        fields = ApplicationCreateSerializer.Meta.fields + [
            'organization_name', 'internship_duration', 'country', 'level',
            'working_hours', 'screenshot'
        ]


class MilitaryServiceCreateSerializer(ApplicationCreateSerializer):
    class Meta(ApplicationCreateSerializer.Meta):
        fields = ApplicationCreateSerializer.Meta.fields + [
            'service_start_date', 'service_end_date', 'military_unit', 'level',
            'working_hours', 'screenshot'
        ]


class VolunteerServiceCreateSerializer(ApplicationCreateSerializer):
    class Meta(ApplicationCreateSerializer.Meta):
        fields = ApplicationCreateSerializer.Meta.fields + [
            'service_type', 'activity_name', 'activity_date', 'level',
            'working_hours', 'screenshot'
        ]


class HonoraryTitleCreateSerializer(ApplicationCreateSerializer):
    class Meta(ApplicationCreateSerializer.Meta):
        fields = ApplicationCreateSerializer.Meta.fields + [
            'title_name', 'awarding_organization', 'awarding_date', 'level', 'screenshot'
        ]


class SocialWorkCreateSerializer(ApplicationCreateSerializer):
    class Meta(ApplicationCreateSerializer.Meta):
        fields = ApplicationCreateSerializer.Meta.fields + [
            'organization', 'work_period', 'work_description', 'level',
            'working_hours', 'screenshot'
        ]


class SportsCompetitionCreateSerializer(ApplicationCreateSerializer):
    class Meta(ApplicationCreateSerializer.Meta):
        fields = ApplicationCreateSerializer.Meta.fields + [
            'competition_name', 'competition_date', 'achievement', 'level', 'screenshot'
        ]


# 申请汇总序列化器
class ApplicationSummarySerializer(serializers.Serializer):
    """申请汇总序列化器"""
    total_applications = serializers.IntegerField()
    pending_review = serializers.IntegerField()
    approved = serializers.IntegerField()
    rejected = serializers.IntegerField()

    by_category = serializers.DictField()
    by_type = serializers.DictField()


class ApplicationStatsSerializer(serializers.Serializer):
    """申请统计序列化器"""
    total_count = serializers.IntegerField()
    pending_count = serializers.IntegerField()
    approved_count = serializers.IntegerField()
    rejected_count = serializers.IntegerField()

    category_stats = serializers.DictField()
    type_stats = serializers.DictField()
    monthly_trend = serializers.ListField()


# 审核相关序列化器（保持不变，但模型指向Application）
class FirstReviewActionSerializer(serializers.Serializer):
    result = serializers.ChoiceField(choices=[('passed', '通过'), ('failed', '不通过')], required=True)
    first_review_comment = serializers.CharField(required=False, allow_blank=True, max_length=500)


class SecondReviewActionSerializer(serializers.Serializer):
    result = serializers.ChoiceField(choices=[('passed', '通过'), ('failed', '不通过')], required=True)
    second_review_comment = serializers.CharField(required=False, allow_blank=True, max_length=500)
    bonus_points = serializers.DecimalField(
        max_digits=7,
        decimal_places=4,
        required=False,
        min_value=0,
        help_text="加分分数（仅二审通过时有效）"
    )

    def validate_bonus_points(self, value):
        if value and value < 0:
            raise serializers.ValidationError("加分分数不能为负数")
        return value


class BatchFirstReviewSerializer(serializers.Serializer):
    application_ids = serializers.ListField(
        child=serializers.UUIDField(),
        help_text="申请ID列表"
    )
    result = serializers.ChoiceField(choices=[('passed', '通过'), ('failed', '不通过')], required=True)
    first_review_comment = serializers.CharField(required=False, allow_blank=True, max_length=500)

    def validate_application_ids(self, value):
        if not value:
            raise serializers.ValidationError("申请ID列表不能为空")
        if len(value) > 100:
            raise serializers.ValidationError("一次最多审核100个申请")
        return value


class ReviewRecordSerializer(serializers.ModelSerializer):
    """审核记录序列化器"""
    first_reviewer_name = serializers.CharField(source='first_reviewer.name', read_only=True)
    second_reviewer_name = serializers.CharField(source='second_reviewer.name', read_only=True)
    student_name = serializers.CharField(source='user.name', read_only=True)
    student_id = serializers.CharField(source='user.school_id', read_only=True)
    college = serializers.CharField(source='user.college', read_only=True)
    application_type_display = serializers.CharField(source='get_application_type_display', read_only=True)
    current_stage = serializers.SerializerMethodField()

    class Meta:
        model = Application
        fields = [
            'id', 'application_type', 'application_type_display', 'title',
            'student_name', 'student_id', 'college',
            'first_reviewer_name', 'first_review_comment', 'first_reviewed_at',
            'second_reviewer_name', 'second_review_comment', 'second_reviewed_at',
            'review_status', 'result', 'bonus_points', 'college_opinion', 'current_stage', 'created_at'
        ]
        read_only_fields = fields

    def get_current_stage(self, obj):
        return obj.get_current_review_stage()


class PendingReviewSerializer(serializers.ModelSerializer):
    """待审核申请列表序列化器"""
    student_name = serializers.CharField(source='user.name', read_only=True)
    student_id = serializers.CharField(source='user.school_id', read_only=True)
    college = serializers.CharField(source='user.college', read_only=True)
    major = serializers.CharField(source='user.major', read_only=True)
    application_type_display = serializers.CharField(source='get_application_type_display', read_only=True)
    current_stage = serializers.SerializerMethodField()
    days_pending = serializers.SerializerMethodField()

    class Meta:
        model = Application
        fields = [
            'id', 'application_type', 'application_type_display', 'title',
            'student_name', 'student_id', 'college', 'major',
            'review_status', 'current_stage', 'days_pending', 'created_at'
        ]

    def get_current_stage(self, obj):
        return obj.get_current_review_stage()

    def get_days_pending(self, obj):
        from django.utils import timezone
        if obj.review_status == 'pending':
            delta = timezone.now() - obj.created_at
            return delta.days
        return 0


# 按类型筛选的序列化器
class ApplicationTypeFilterSerializer(serializers.Serializer):
    """按类型筛选序列化器"""
    application_type = serializers.ChoiceField(choices=Application.APPLICATION_TYPES, required=False)
    category = serializers.ChoiceField(choices=[
        ('english', '英语成绩'),
        ('academic', '学术专长'),
        ('comprehensive', '综合表现')
    ], required=False)


# 导出数据序列化器
class ApplicationExportSerializer(serializers.ModelSerializer):
    """申请导出序列化器"""
    student_name = serializers.CharField(source='user.name', read_only=True)
    student_id = serializers.CharField(source='user.school_id', read_only=True)
    college = serializers.CharField(source='user.college', read_only=True)
    major = serializers.CharField(source='user.major', read_only=True)
    application_type_display = serializers.CharField(source='get_application_type_display', read_only=True)
    review_status_display = serializers.CharField(source='get_review_status_display', read_only=True)
    first_reviewer_name = serializers.CharField(source='first_reviewer.name', read_only=True)
    second_reviewer_name = serializers.CharField(source='second_reviewer.name', read_only=True)

    class Meta:
        model = Application
        fields = [
            'id', 'application_type_display', 'title', 'description',
            'student_name', 'student_id', 'college', 'major',
            'review_status_display', 'result', 'bonus_points',
            'first_reviewer_name', 'first_review_comment', 'first_reviewed_at',
            'second_reviewer_name', 'second_review_comment', 'second_reviewed_at',
            'created_at', 'updated_at'
        ]