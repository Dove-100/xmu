# create_test_data.py
import os
import sys
import django
import random
from datetime import date, timedelta

# 添加项目根目录到 Python 路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(project_root)

# 设置 Django 环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'xmu_app.settings')

try:
    django.setup()
    print("Django 环境设置成功")
except Exception as e:
    print(f"Django 设置失败: {e}")
    sys.exit(1)

from material.models import Application
from user.models import User
from score.models import AcademicPerformance
from django.utils import timezone


def create_test_users():
    """创建测试用户"""
    users = []

    # 检查是否已存在测试用户
    if User.objects.filter(name='student1').exists():
        print("测试用户已存在，使用现有用户")
        return User.objects.all()

    print("创建测试用户...")

    colleges = ['计算机学院', '软件学院', '信息学院', '电子学院', '管理学院']
    majors = ['计算机科学与技术', '软件工程', '人工智能', '数据科学', '网络工程']

    # 创建学生用户
    for i in range(1, 11):  # 创建10个学生
        try:
            user = User.objects.create_user(
                password='password123',
                name=f'学生{i}',
                user_type='student',
                school_id=f'202300100{i}',
                college=random.choice(colleges),
                major=random.choice(majors),
                grade='2023级',
                class_name=f'班{i}',
                contact=f'1380013800{i}'
            )
            users.append(user)
            print(f'创建学生用户: {user.name} ({user.school_id})')
        except Exception as e:
            print(f'创建学生用户失败: {e}')

    # 创建教师用户
    for i in range(1, 4):  # 创建3个教师
        try:
            user = User.objects.create_user(
                password='password123',
                name=f'教师{i}',
                user_type='teacher',
                school_id=f'T202300{i}',
                college=random.choice(colleges),
                title=random.choice(['教授', '副教授', '讲师']),
                contact=f'1390013900{i}'
            )
            users.append(user)
            print(f'创建教师用户: {user.name} ({user.school_id})')
        except Exception as e:
            print(f'创建教师用户失败: {e}')

    # 创建管理员
    try:
        admin_user = User.objects.create_user(
            password='admin123',
            name='系统管理员',
            user_type='admin',
            school_id='A2023001',
            college='教务处',
            contact='13700137001'
        )
        users.append(admin_user)
        print(f'创建管理员用户: {admin_user.name}')
    except Exception as e:
        print(f'创建管理员失败: {e}')

    return users


def create_academic_performances(users):
    """创建学业成绩数据"""
    student_users = [u for u in users if u.user_type == 'student']
    performances = []

    for user in student_users:
        # 检查是否已存在
        if AcademicPerformance.objects.filter(user=user).exists():
            continue

        try:
            performance = AcademicPerformance.objects.create(
                user=user,
                gpa=round(random.uniform(3.0, 4.0), 4),
                weighted_score=round(random.uniform(75.0, 95.0), 4),
                total_courses=random.randint(30, 50),
                total_credits=round(random.uniform(120.0, 160.0), 4),
                gpa_ranking=random.randint(1, 100),
                ranking_dimension='专业排名',
                failed_courses=random.randint(0, 2),
                academic_score=round(random.uniform(60.0, 80.0), 4),
                academic_expertise_score=round(random.uniform(0.0, 15.0), 4),
                comprehensive_performance_score=round(random.uniform(0.0, 5.0), 4),
                total_comprehensive_score=round(random.uniform(65.0, 95.0), 4)
            )
            performances.append(performance)
            print(f'创建学业成绩: {user.name} - GPA: {performance.gpa}')
        except Exception as e:
            print(f'创建学业成绩失败: {e}')

    return performances


def create_english_applications(users):
    """创建英语成绩申请"""
    student_users = [u for u in users if u.user_type == 'student']
    applications = []

    for user in student_users:
        # 英语四级
        try:
            app1 = Application.objects.create(
                application_type='english_cet4',
                user=user,
                title=f'{user.name}的英语四级成绩',
                exam_score=random.randint(400, 550),
                exam_date=date(2023, 12, 1),
                user_explanation=f'{user.name}的英语四级成绩证明，希望获得加分',
                review_status=random.choice(['pending', 'first_approved', 'approved', 'rejected'])
            )
            applications.append(app1)
            print(f'创建英语四级申请: {app1.title} - 成绩: {app1.exam_score}')
        except Exception as e:
            print(f'创建英语四级申请失败: {e}')

        # 英语六级
        try:
            app2 = Application.objects.create(
                application_type='english_cet6',
                user=user,
                title=f'{user.name}的英语六级成绩',
                exam_score=random.randint(380, 520),
                exam_date=date(2023, 6, 1),
                user_explanation=f'{user.name}的英语六级成绩证明',
                review_status=random.choice(['pending', 'first_approved', 'approved'])
            )
            applications.append(app2)
            print(f'创建英语六级申请: {app2.title} - 成绩: {app2.exam_score}')
        except Exception as e:
            print(f'创建英语六级申请失败: {e}')

    return applications


def create_academic_paper_applications(users):
    """创建学术论文申请"""
    student_users = [u for u in users if u.user_type == 'student']
    applications = []

    paper_topics = [
        '基于深度学习的图像识别研究',
        '区块链技术在金融领域的应用',
        '人工智能在医疗诊断中的实践',
        '大数据分析在电商平台的应用',
        '云计算环境下的数据安全研究',
        '物联网智能家居系统设计',
        '自然语言处理在智能客服中的应用',
        '计算机视觉在自动驾驶中的研究'
    ]

    for user in student_users[:5]:  # 前5个学生创建论文
        try:
            topic = random.choice(paper_topics)
            app = Application.objects.create(
                application_type='academic_paper',
                user=user,
                title=topic,
                paper_doi=f'10.1000/test.{random.randint(1000, 9999)}',
                description=f'本文深入研究了{topic}，提出了创新性的解决方案',
                user_explanation=f'{user.name}作为第一作者发表的学术论文',
                review_status=random.choice(['pending', 'first_approved', 'approved'])
            )
            applications.append(app)
            print(f'创建学术论文申请: {app.title}')
        except Exception as e:
            print(f'创建学术论文申请失败: {e}')

    return applications


def create_patent_applications(users):
    """创建专利著作申请"""
    student_users = [u for u in users if u.user_type == 'student']
    applications = []

    patent_types = ['发明专利', '实用新型专利', '外观设计专利', '软件著作权']
    patent_names = [
        '智能家居控制系统',
        '移动支付安全方法',
        '无人机导航系统',
        '智能推荐算法',
        '数据加密装置',
        '人脸识别门禁系统',
        '智能医疗诊断设备'
    ]

    for user in student_users[3:8]:  # 中间5个学生创建专利
        try:
            app = Application.objects.create(
                application_type='patent_work',
                user=user,
                title=f'{random.choice(patent_names)} - {random.choice(patent_types)}',
                patent_number=f'ZL2023{random.randint(1000000, 9999999)}.X',
                patent_type=random.choice(patent_types),
                user_explanation=f'{user.name}申请的{random.choice(patent_types)}',
                review_status=random.choice(['pending', 'first_approved', 'approved'])
            )
            applications.append(app)
            print(f'创建专利著作申请: {app.title}')
        except Exception as e:
            print(f'创建专利著作申请失败: {e}')

    return applications


def create_competition_applications(users):
    """创建学业竞赛申请"""
    student_users = [u for u in users if u.user_type == 'student']
    applications = []

    competition_levels = ['A+', 'A', 'A-', 'B+', 'B']
    competition_names = [
        '数学建模竞赛',
        '程序设计竞赛',
        '电子设计竞赛',
        '机器人竞赛',
        '创业计划大赛',
        '人工智能创新大赛',
        '软件设计大赛'
    ]

    for user in student_users:
        try:
            app = Application.objects.create(
                application_type='academic_competition',
                user=user,
                title=f'{random.choice(competition_levels)}级{random.choice(competition_names)}',
                competition_level=random.choice(competition_levels),
                competition_name=random.choice(competition_names),
                competition_specific_name=f'第{random.randint(1, 10)}届{random.choice(competition_names)}',
                user_explanation=f'{user.name}参与的{random.choice(competition_names)}，获得优异成绩',
                review_status=random.choice(['pending', 'first_approved', 'approved'])
            )
            applications.append(app)
            print(f'创建学业竞赛申请: {app.title}')
        except Exception as e:
            print(f'创建学业竞赛申请失败: {e}')

    return applications


def create_volunteer_applications(users):
    """创建志愿服务申请"""
    student_users = [u for u in users if u.user_type == 'student']
    applications = []

    activities = [
        '社区环保志愿服务',
        '敬老院关爱活动',
        '支教志愿服务',
        '大型赛事志愿服务',
        '疫情防控志愿服务',
        '校园迎新志愿服务',
        '图书馆整理志愿服务'
    ]

    for user in student_users:
        try:
            activity_date = date(2023, random.randint(1, 12), random.randint(1, 28))
            app = Application.objects.create(
                application_type='volunteer_service',
                user=user,
                title=random.choice(activities),
                activity_name=random.choice(activities),
                activity_date=activity_date,
                working_hours=round(random.uniform(5, 40), 1),
                level=random.choice(['university', 'college']),
                service_type='hours',
                user_explanation=f'{user.name}参与的{random.choice(activities)}，累计服务{round(random.uniform(5, 40), 1)}小时',
                review_status=random.choice(['pending', 'first_approved', 'approved'])
            )
            applications.append(app)
            print(f'创建志愿服务申请: {app.title} - {app.working_hours}小时')
        except Exception as e:
            print(f'创建志愿服务申请失败: {e}')

    return applications


def create_innovation_project_applications(users):
    """创建大创项目申请"""
    student_users = [u for u in users if u.user_type == 'student']
    applications = []

    projects = [
        '智能校园管理系统开发',
        '基于AI的学习助手',
        '校园二手交易平台',
        '在线教育平台优化',
        '智能图书馆管理系统',
        '智慧食堂点餐系统',
        '校园导航小程序开发'
    ]

    for user in student_users[:7]:  # 前7个学生创建大创项目
        try:
            app = Application.objects.create(
                application_type='innovation_project',
                user=user,
                title=random.choice(projects),
                project_name=random.choice(projects),
                project_level=random.choice(['national', 'provincial', 'university']),
                project_duration=f'{random.randint(6, 24)}个月',
                user_explanation=f'{user.name}主持的大创项目"{random.choice(projects)}"',
                review_status=random.choice(['pending', 'first_approved', 'approved'])
            )
            applications.append(app)
            print(f'创建大创项目申请: {app.title} - {app.project_level}')
        except Exception as e:
            print(f'创建大创项目申请失败: {e}')

    return applications


def create_honorary_title_applications(users):
    """创建荣誉称号申请"""
    student_users = [u for u in users if u.user_type == 'student']
    applications = []

    titles = [
        '三好学生',
        '优秀学生干部',
        '学习标兵',
        '社会实践先进个人',
        '志愿服务先进个人',
        '优秀团员',
        '创新创业之星'
    ]

    organizations = [
        '学校学生处',
        '学院团委',
        '学校团委',
        '学生工作部',
        '教务处',
        '创新创业学院'
    ]

    for user in student_users:
        try:
            awarding_date = date(2023, random.randint(6, 12), random.randint(1, 28))
            app = Application.objects.create(
                application_type='honorary_title',
                user=user,
                title=random.choice(titles),
                title_name=random.choice(titles),
                awarding_organization=random.choice(organizations),
                awarding_date=awarding_date,
                level=random.choice(['university', 'college']),
                user_explanation=f'{user.name}获得的{random.choice(titles)}荣誉称号',
                review_status=random.choice(['pending', 'first_approved', 'approved'])
            )
            applications.append(app)
            print(f'创建荣誉称号申请: {app.title}')
        except Exception as e:
            print(f'创建荣誉称号申请失败: {e}')

    return applications


def main():
    """主函数"""
    print("开始创建测试数据...")

    try:
        # 创建测试用户
        users = create_test_users()

        if not users:
            print("没有创建任何用户，退出")
            return

        # 创建学业成绩
        performances = create_academic_performances(users)

        # 创建各种类型的申请
        all_applications = []
        all_applications.extend(create_english_applications(users))
        all_applications.extend(create_academic_paper_applications(users))
        all_applications.extend(create_patent_applications(users))
        all_applications.extend(create_competition_applications(users))
        all_applications.extend(create_volunteer_applications(users))
        all_applications.extend(create_innovation_project_applications(users))
        all_applications.extend(create_honorary_title_applications(users))

        # 统计信息
        print(f"\n测试数据创建完成！")
        print(f"用户总数: {len(users)}")
        print(f"学业成绩记录: {len(performances)}")
        print(f"申请总数: {len(all_applications)}")

        # 按类型统计
        from django.db.models import Count
        type_stats = Application.objects.values('application_type').annotate(
            count=Count('id')
        )
        print("\n申请类型统计:")
        for stat in type_stats:
            print(f"  {stat['application_type']}: {stat['count']}个")

        # 按状态统计
        status_stats = Application.objects.values('review_status').annotate(
            count=Count('id')
        )
        print("\n审核状态统计:")
        for stat in status_stats:
            print(f"  {stat['review_status']}: {stat['count']}个")

        print(f"\n测试用户登录信息:")
        student_users = [u for u in users if u.user_type == 'student']
        for user in student_users[:3]:  # 显示前3个学生的登录信息
            print(f"  用户名: {user.name}, 密码: password123")

    except Exception as e:
        print(f"创建测试数据时出错: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()