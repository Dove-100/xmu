# users/serializers.py
from django.contrib.auth import authenticate
from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import User





class LoginSerializer(serializers.Serializer):
    school_id = serializers.CharField()
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})

    def validate(self, data):
        school_id = data.get('school_id')
        password = data.get('password')

        if school_id and password:
            # 使用 authenticate 验证用户
            user = authenticate(username=school_id, password=password)

            if user:
                if not user.is_active:
                    raise serializers.ValidationError("账号已被禁用")
                data['user'] = user
                return data
            else:
                raise serializers.ValidationError("学号/工号或密码错误")
        else:
            raise serializers.ValidationError("请提供学号/工号和密码")


class UserSerializer(serializers.ModelSerializer):
    """用户序列化器"""
    user_type_display = serializers.CharField(source='get_user_type_display', read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'school_id', 'name', 'user_type', 'user_type_display',
            'college', 'grade', 'major', 'class_name',
            'title', 'contact', 'has_postgraduate_qualification',
            'is_applying_postgraduate', 'is_active', 'date_joined'
        ]
        read_only_fields = ['id', 'date_joined']


class UserCreateSerializer(serializers.ModelSerializer):
    """用户创建序列化器"""
    password = serializers.CharField(write_only=True, min_length=6)
    password_confirm = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = [
            'school_id', 'name', 'user_type', 'college', 'grade', 'major',
            'class_name', 'title', 'contact', 'password', 'password_confirm'
        ]

    def validate(self, data):
        # 验证密码确认
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError("两次输入的密码不一致")

        # 验证学号/工号唯一性
        if User.objects.filter(school_id=data['school_id']).exists():
            raise serializers.ValidationError("该学号/工号已存在")

        # 根据用户类型验证必填字段
        if data['user_type'] == 'student':
            if not data.get('grade') or not data.get('major'):
                raise serializers.ValidationError("学生必须填写年级和专业")
        elif data['user_type'] == 'teacher':
            if not data.get('title'):
                raise serializers.ValidationError("教师必须填写职称")

        return data

    def create(self, validated_data):
        # 移除密码确认字段
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')

        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserUpdateSerializer(serializers.ModelSerializer):
    """用户更新序列化器"""

    class Meta:
        model = User
        fields = [
            'name', 'college', 'grade', 'major', 'class_name',
            'title', 'contact', 'has_postgraduate_qualification',
            'is_applying_postgraduate', 'is_active'
        ]


class PasswordResetSerializer(serializers.Serializer):
    """密码重置序列化器"""
    new_password = serializers.CharField(write_only=True, min_length=6)
    new_password_confirm = serializers.CharField(write_only=True, min_length=6)

    def validate(self, data):
        if data['new_password'] != data['new_password_confirm']:
            raise serializers.ValidationError("两次输入的密码不一致")
        return data


class BulkUserCreateSerializer(serializers.Serializer):
    """批量用户创建序列化器"""
    users = serializers.ListField(
        child=serializers.DictField(),
        help_text="用户列表，每个用户包含 school_id, name, user_type 等字段"
    )

    def validate_users(self, value):
        if len(value) > 100:
            raise serializers.ValidationError("一次最多创建100个用户")

        school_ids = [user.get('school_id') for user in value]
        existing_users = User.objects.filter(school_id__in=school_ids)
        if existing_users.exists():
            existing_ids = [user.school_id for user in existing_users]
            raise serializers.ValidationError(f"以下学号/工号已存在: {', '.join(existing_ids)}")

        return value