# -*- coding: utf-8 -*-
{
    'name': "nhan_su",

    'summary': """
        Module Quản lý Nhân sự & Tài sản tích hợp
    """,

    'description': """
        Quản lý hồ sơ nhân viên kết hợp quản lý tài sản cố định:
        - Hồ sơ nhân sự
        - Quản lý tài sản (Mua, Khấu hao, Thanh lý)
        - Tự động ghi sổ kế toán
    """,

    'author': "My Company",
    'website': "http://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    'category': 'Uncategorized',
    'version': '0.1',

    # --- SỬA LẠI PHẦN NÀY (QUAN TRỌNG) ---
    # Thêm 'hr' để dùng thông tin nhân viên chuẩn
    # Thêm 'account' để dùng tính năng ghi sổ kế toán
    'depends': ['base', 'hr', 'account'],

    # always loaded
   'data': [
        'security/ir.model.access.csv',
        'data/sequence.xml',
        'views/nhan_vien.xml',
        
        # 'views/menu.xml',  <-- Đã khóa đúng
        
        'views/tai_san_view.xml',
        'views/tai_san_actions.xml',
        
        # --- ĐƯA FILE NÀY LÊN TRÊN MENU ---
        'views/loai_taisan_views.xml',  # (Chứa Action của Loại tài sản)
        
        # --- FILE MENU PHẢI NẰM CUỐI CÙNG ---
        'views/tai_san_menus.xml',  
        'data/cron_job.xml',# (Gọi Action ở trên nên phải nằm sau)
    ],
    'license': 'LGPL-3', # Thêm dòng này để đỡ bị cảnh báo log
}