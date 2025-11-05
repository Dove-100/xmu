import uuid

from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils import timezone

from user.models import User


class ReviewMixin(models.Model):
    """审核混入类"""
    REVIEW_STATUS = [
        ('pending', '待一审'),
        ('first_reviewing', '一审中'),
        ('first_approved', '一审通过'),
        ('first_rejected', '一审不通过'),
        ('second_reviewing', '二审中'),
        ('approved', '审核通过'),
        ('rejected', '审核不通过'),
    ]

    # 一审相关字段
    first_reviewer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='first_reviewed_%(class)s',
        verbose_name='一审老师'
    )
    first_review_comment = models.TextField(blank=True, null=True, verbose_name='一审意见')
    first_reviewed_at = models.DateTimeField(null=True, blank=True, verbose_name='一审时间')

    # 二审相关字段
    second_reviewer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='second_reviewed_%(class)s',
        verbose_name='二审老师'
    )
    second_review_comment = models.TextField(blank=True, null=True, verbose_name='二审意见')
    second_reviewed_at = models.DateTimeField(null=True, blank=True, verbose_name='二审时间')

    # 审核状态
    review_status = models.CharField(
        max_length=20,
        choices=REVIEW_STATUS,
        default='pending',
        verbose_name='审核状态'
    )

    # 审核结果和加分（所有申请类型共用）
    result = models.CharField(
        max_length=10,
        choices=[('passed', '通过'), ('failed', '不通过')],
        blank=True,
        null=True,
        verbose_name='结果'
    )
    bonus_points = models.DecimalField(
        max_digits=7,
        decimal_places=4,
        default=0,
        verbose_name='加分'
    )
    college_opinion = models.TextField(blank=True, null=True, verbose_name='学院意见')

    class Meta:
        abstract = True

    def get_current_review_stage(self):
        """获取当前审核阶段"""
        if self.review_status in ['pending', 'first_reviewing']:
            return 'first_review'
        elif self.review_status in ['first_approved', 'second_reviewing']:
            return 'second_review'
        else:
            return 'completed'

    def can_first_review(self, reviewer):
        """检查是否可以一审"""
        return (reviewer.user_type in ['teacher', 'admin'] and
                self.review_status in ['pending', 'first_reviewing'])

    def can_second_review(self, reviewer):
        """检查是否可以二审"""
        return (reviewer.user_type in ['teacher', 'admin'] and
                self.review_status in ['first_approved', 'second_reviewing'])

    def perform_first_review(self, reviewer, result, review_comment=""):
        """执行一审"""
        if not self.can_first_review(reviewer):
            return False, "当前状态无法进行一审"

        self.first_reviewer = reviewer
        self.first_review_comment = review_comment
        self.first_reviewed_at = timezone.now()

        if result == 'passed':
            self.review_status = 'first_approved'
            message = "一审通过，等待二审"
        else:
            self.review_status = 'first_rejected'
            self.result = 'failed'
            message = "一审不通过"

        self.save()
        return True, message

    def perform_second_review(self, reviewer, result, review_comment="", bonus_points=None):
        """执行二审"""
        if not self.can_second_review(reviewer):
            return False, "当前状态无法进行二审"

        self.second_reviewer = reviewer
        self.second_review_comment = review_comment
        self.second_reviewed_at = timezone.now()

        if result == 'passed':
            self.review_status = 'approved'
            self.result = 'passed'
            if bonus_points is not None:
                self.bonus_points = bonus_points
            message = "二审通过"
        else:
            self.review_status = 'rejected'
            self.result = 'failed'
            message = "二审不通过"

        self.save()
        return True, message




class Application(ReviewMixin):
    """统一的申请表"""

    # 申请类型
    APPLICATION_TYPES = [
        # 英语成绩类
        ('english_cet4', '大学英语四级'),
        ('english_cet6', '大学英语六级'),

        # 学术专长类
        ('academic_paper', '学术论文'),
        ('patent_work', '专利著作'),
        ('academic_competition', '学业竞赛'),
        ('innovation_project', '大创项目'),
        ('ccf_csp', 'CCF CSP认证'),

        # 综合表现类
        ('international_internship', '国际组织实习'),
        ('military_service', '参军入伍'),
        ('volunteer_service', '志愿服务'),
        ('honorary_title', '荣誉称号'),
        ('social_work', '社会工作'),
        ('sports_competition', '体育比赛'),
    ]

    # 竞赛级别
    COMPETITION_LEVELS = [
        ('A+', 'A+级'),
        ('A', 'A级'),
        ('A-', 'A-级'),
        ('B+', 'B+级'),
        ('B', 'B级'),
    ]

    # 项目级别
    PROJECT_LEVELS = [
        ('national', '国家级'),
        ('provincial', '省级'),
        ('university', '校级'),
    ]

    # 通用级别
    LEVELS = [
        ('national', '国家级'),
        ('provincial', '省级'),
        ('university', '校级'),
        ('college', '院级'),
    ]

    # 志愿服务类型
    SERVICE_TYPES = [
        ('hours', '志愿工时'),
        ('recognition', '志愿表彰'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='applications', verbose_name='用户')

    # 申请基本信息
    application_type = models.CharField(
        max_length=50,
        choices=APPLICATION_TYPES,
        verbose_name='申请类型'
    )
    title = models.CharField(max_length=200, verbose_name='申请标题', help_text='例如：论文标题、竞赛名称等')
    description = models.TextField(blank=True, null=True, verbose_name='详细描述')

    # 通用字段
    level = models.CharField(max_length=20, choices=LEVELS, blank=True, null=True, verbose_name='级别')
    working_hours = models.DecimalField(max_digits=7, decimal_places=2, blank=True, null=True, verbose_name='工时数')
    screenshot = models.FileField(
        upload_to='applications/%Y/%m/%d/',
        blank=True,
        null=True,
        verbose_name='证明材料',
        validators=[FileExtensionValidator(
            allowed_extensions=['jpg', 'jpeg', 'png', 'gif', 'pdf']
        )]
    )

    # 文件类型字段，用于记录上传的文件类型
    # file_type = models.CharField(
    #     max_length=10,
    #     choices=[
    #         ('image', '图片'),
    #         ('pdf', 'PDF文件'),
    #     ],
    #     blank=True,
    #     null=True,
    #     verbose_name='文件类型'
    # )
    user_explanation = models.TextField(blank=True, null=True, verbose_name='用户说明')

    # 英语成绩特有字段
    exam_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name='考试成绩'
    )
    exam_date = models.DateField(blank=True, null=True, verbose_name='考试日期')
    meets_standard = models.BooleanField(null=True, blank=True, verbose_name='是否达到标准')

    # 学术专长特有字段
    paper_doi = models.CharField(max_length=100, blank=True, null=True, verbose_name='论文DOI')

    patent_number = models.CharField(max_length=50, blank=True, null=True, verbose_name='专利号')
    patent_type = models.CharField(max_length=50, blank=True, null=True, verbose_name='专利类型')

    competition_name = models.CharField(max_length=200, blank=True, null=True, verbose_name='竞赛名称')
    competition_specific_name = models.CharField(max_length=200, blank=True, null=True, verbose_name='具体竞赛名称')
    competition_level = models.CharField(max_length=5, choices=COMPETITION_LEVELS, blank=True, null=True,
                                         verbose_name='竞赛级别')

    project_name = models.CharField(max_length=200, blank=True, null=True, verbose_name='项目名称')
    project_level = models.CharField(max_length=20, choices=PROJECT_LEVELS, blank=True, null=True,
                                     verbose_name='项目级别')
    project_duration = models.CharField(max_length=100, blank=True, null=True, verbose_name='项目周期')

    ccf_score = models.IntegerField(blank=True, null=True, verbose_name='CCF CSP分数')
    certification_date = models.DateField(blank=True, null=True, verbose_name='认证日期')

    # 综合表现特有字段
    organization_name = models.CharField(max_length=200, blank=True, null=True, verbose_name='组织名称')
    internship_duration = models.CharField(max_length=100, blank=True, null=True, verbose_name='实习时长')
    country = models.CharField(max_length=100, blank=True, null=True, verbose_name='国家')

    service_start_date = models.DateField(blank=True, null=True, verbose_name='开始时间')
    service_end_date = models.DateField(blank=True, null=True, verbose_name='结束时间')
    military_unit = models.CharField(max_length=200, blank=True, null=True, verbose_name='服役部队')

    service_type = models.CharField(max_length=20, choices=SERVICE_TYPES, blank=True, null=True,
                                    verbose_name='服务类型')
    activity_name = models.CharField(max_length=200, blank=True, null=True, verbose_name='活动名称')
    activity_date = models.DateField(blank=True, null=True, verbose_name='活动日期')

    title_name = models.CharField(max_length=200, blank=True, null=True, verbose_name='荣誉称号名称')
    awarding_organization = models.CharField(max_length=200, blank=True, null=True, verbose_name='授予单位')
    awarding_date = models.DateField(blank=True, null=True, verbose_name='授予日期')

    organization = models.CharField(max_length=200, blank=True, null=True, verbose_name='工作组织')
    work_period = models.CharField(max_length=100, blank=True, null=True, verbose_name='工作时间')
    work_description = models.TextField(blank=True, null=True, verbose_name='工作描述')

    competition_date = models.DateField(blank=True, null=True, verbose_name='比赛日期')
    achievement = models.CharField(max_length=100, blank=True, null=True, verbose_name='取得成绩')

    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'application'
        verbose_name = '统一申请'
        verbose_name_plural = '统一申请'
        indexes = [
            models.Index(fields=['application_type', 'review_status']),
            models.Index(fields=['user', 'application_type']),
        ]

    def __str__(self):
        return f"{self.user.name}的{self.get_application_type_display()}申请"

    def get_level_display(self):
        """获取级别显示名称"""
        return dict(self.LEVELS).get(self.level, self.level)

    def get_competition_level_display(self):
        """获取竞赛级别显示名称"""
        return dict(self.COMPETITION_LEVELS).get(self.competition_level, self.competition_level)

    def get_project_level_display(self):
        """获取项目级别显示名称"""
        return dict(self.PROJECT_LEVELS).get(self.project_level, self.project_level)

    def get_service_type_display(self):
        """获取服务类型显示名称"""
        return dict(self.SERVICE_TYPES).get(self.service_type, self.service_type)

    def save(self, *args, **kwargs):
        # 自动设置标题（如果未提供）
        if not self.title:
            self.title = self.generate_default_title()

        # 自动计算英语成绩是否达标
        if self.application_type in ['english_cet4', 'english_cet6'] and self.exam_score is not None:
            self.meets_standard = self.exam_score >= 425

        super().save(*args, **kwargs)

    def generate_default_title(self):
        """生成默认标题"""
        type_display = self.get_application_type_display()

        if self.application_type in ['english_cet4', 'english_cet6']:
            return f"{type_display}成绩申请"
        elif self.application_type == 'academic_paper' and self.paper_doi:
            return f"论文：{self.paper_doi}"
        elif self.application_type == 'patent_work' and self.patent_number:
            return f"专利：{self.patent_number}"
        elif self.application_type == 'academic_competition' and self.competition_name:
            return f"{self.competition_name}竞赛"
        elif self.application_type == 'innovation_project' and self.project_name:
            return f"大创项目：{self.project_name}"
        elif self.application_type == 'honorary_title' and self.title_name:
            return f"荣誉称号：{self.title_name}"
        else:
            return f"{type_display}申请"

    def get_application_type_display(self):
        """重写此方法以返回申请类型显示名称"""
        return dict(self.APPLICATION_TYPES).get(self.application_type, self.application_type)

    def clean(self):
        """数据验证"""
        from django.core.exceptions import ValidationError

        # 验证必填字段
        required_fields = self.get_required_fields()
        for field in required_fields:
            if not getattr(self, field):
                raise ValidationError(f"{self.get_field_verbose_name(field)}是必填字段")

    def get_required_fields(self):
        """根据申请类型返回必填字段列表"""
        base_required = ['application_type', 'title']

        type_specific_required = {
            'english_cet4': ['exam_score', 'exam_date'],
            'english_cet6': ['exam_score', 'exam_date'],
            'academic_paper': ['paper_doi'],
            'patent_work': ['patent_number', 'patent_type'],
            'academic_competition': ['competition_level', 'competition_name'],
            'innovation_project': ['project_name', 'project_level'],
            'ccf_csp': ['ccf_score', 'certification_date'],
            'international_internship': ['organization_name', 'internship_duration'],
            'military_service': ['service_start_date', 'service_end_date', 'military_unit'],
            'volunteer_service': ['activity_name', 'activity_date'],
            'honorary_title': ['title_name', 'awarding_organization', 'awarding_date'],
            'social_work': ['organization', 'work_period'],
            'sports_competition': ['competition_name', 'competition_date', 'achievement'],
        }

        return base_required + type_specific_required.get(self.application_type, [])

    def get_field_verbose_name(self, field_name):
        """获取字段的verbose_name"""
        try:
            return self._meta.get_field(field_name).verbose_name
        except:
            return field_name

    @property
    def is_english_application(self):
        """是否是英语成绩申请"""
        return self.application_type in ['english_cet4', 'english_cet6']

    @property
    def is_academic_application(self):
        """是否是学术专长申请"""
        academic_types = [
            'academic_paper', 'patent_work', 'academic_competition',
            'innovation_project', 'ccf_csp'
        ]
        return self.application_type in academic_types

    @property
    def is_comprehensive_application(self):
        """是否是综合表现申请"""
        comprehensive_types = [
            'international_internship', 'military_service', 'volunteer_service',
            'honorary_title', 'social_work', 'sports_competition'
        ]
        return self.application_type in comprehensive_types

    def get_category_display(self):
        """获取申请类别"""
        if self.is_english_application:
            return "英语成绩"
        elif self.is_academic_application:
            return "学术专长"
        elif self.is_comprehensive_application:
            return "综合表现"
        else:
            return "其他"