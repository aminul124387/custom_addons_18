# -*- coding: utf-8 -*-
{
    'name': 'WSB School Management System',
    'version': '18.0.1.0.0',
    'category': 'Education',
    'summary': 'WSB English Medium School — Student, Teacher & Classroom Management',
    'description': """
WSB School Management System
==============================
Full English-medium student & teacher management for WSB school, including:

* Student Tracker with Personalized Learning Plans
* Task Completion & Mastery Snapshots
* Mentoring Activity & Help Flags
* Points (Monthly & Year-to-Date)
* HRT Monthly Narratives
* Classroom Observation Log
* Monthly Summary Dashboard
* Teacher Performance Tracker (Attendance / Arrival)
* Composite Scoring & Flag Reports
    """,
    'author': 'WSB School',
    'website': 'https://www.wsbschool.edu',
    'depends': ['base', 'mail', 'hr', 'web'],
    'data': [
        'security/wsb_security.xml',
        'security/ir.model.access.csv',

        'data/wsb_data.xml',

        'views/wsb_student_views.xml',
        'views/wsb_learning_plan_views.xml',
        'views/wsb_task_views.xml',
        'views/wsb_classroom_observation_views.xml',
        'views/wsb_monthly_summary_views.xml',
        'views/wsb_teacher_performance_views.xml',
        'views/wsb_dashboard_views.xml',

        'reports/wsb_student_report.xml',
        'reports/wsb_teacher_report.xml',

        # Load menus LAST
        'views/wsb_menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'wsb_school/static/src/css/wsb_style.css',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
