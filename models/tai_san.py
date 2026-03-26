from odoo import models, fields, api
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta

# ========================================================
# [MỚI THÊM] MODEL: VỊ TRÍ LẮP ĐẶT (PHYSICAL LOCATION)
# ========================================================
class DiaDiem(models.Model):
    _name = 'quanly.diadiem'
    _description = 'Vị trí Lắp đặt Tài sản'
    _order = 'name'

    name = fields.Char(string='Tên Vị trí', required=True)
    code = fields.Char(string='Mã Vị trí')
    parent_id = fields.Many2one('quanly.diadiem', string='Vị trí cha')
    child_ids = fields.One2many('quanly.diadiem', 'parent_id', string='Vị trí con')
    
    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Tên vị trí phải là duy nhất!'),
    ]

# ========================================================
# GIỮ NGUYÊN CÁC MODEL CŨ CỦA BÁC
# ========================================================
class LichSuSuaChua(models.Model):
    _name = 'quanly.suachua'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Phiếu Báo hỏng & Sửa chữa'

    name = fields.Char(string='Tóm tắt sự cố', required=True, tracking=True)
    asset_id = fields.Many2one('quanly.taisan', string='Tài sản', ondelete='cascade', tracking=True)
    employee_report_id = fields.Many2one('hr.employee', string='Người báo cáo', tracking=True)
    report_date = fields.Date(string='Ngày báo hỏng', default=fields.Date.today, tracking=True)
    repair_date = fields.Date(string='Ngày sửa xong', tracking=True)
    cost = fields.Float(string='Chi phí sửa', tracking=True)
    note = fields.Text(string='Ghi chú / Chi tiết lỗi')
    
    state = fields.Selection([
        ('bao_hong', '🚨 Mới báo hỏng'),
        ('dang_sua', '🔧 Đang sửa chữa'),
        ('hoan_thanh', '✅ Đã sửa xong')
    ], string='Trạng thái Phiếu', default='bao_hong', tracking=True)

    def action_dang_sua(self):
        for rec in self:
            rec.state = 'dang_sua'
            if rec.asset_id:
                rec.asset_id.state = 'bao_tri'

    def action_hoan_thanh(self):
        for rec in self:
            rec.state = 'hoan_thanh'
            rec.repair_date = fields.Date.today()
            if rec.asset_id:
                rec.asset_id.state = 'dang_dung'

class LoaiTaiSan(models.Model):
    _name = 'quanly.loai_taisan'
    _description = 'Loại Tài sản'

    name = fields.Char(string='Tên Loại', required=True)
    code = fields.Char(string='Mã Loại', default='New')
    description = fields.Text(string='Mô tả')
    asset_ids = fields.One2many('quanly.taisan', 'category_id', string='Danh sách tài sản')
    total_count = fields.Integer(string='Tổng số lượng', compute='_compute_counts')
    stored_count = fields.Integer(string='Lưu trữ', compute='_compute_counts')
    borrowed_count = fields.Integer(string='Đang sử dụng', compute='_compute_counts')
    broken_count = fields.Integer(string='Hỏng/Thanh lý', compute='_compute_counts')

    @api.depends('asset_ids.state')
    def _compute_counts(self):
        for record in self:
            assets = record.asset_ids
            record.total_count = len(assets)
            record.stored_count = len(assets.filtered(lambda r: r.state == 'luu_tru'))
            record.borrowed_count = len(assets.filtered(lambda r: r.state == 'dang_dung'))
            record.broken_count = len(assets.filtered(lambda r: r.state == 'thanh_ly'))

class AccountMove(models.Model):
    _inherit = 'account.move'
    asset_id = fields.Many2one('quanly.taisan', string='Tài sản liên quan')

class QuanLyTaiSan(models.Model):
    _name = 'quanly.taisan'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Quản lý Tài sản & Tài chính'

    name = fields.Char(string='Tên Tài sản', required=True, tracking=True)
    code = fields.Char(string='Mã Tài sản', default='New', readonly=True)
    category_id = fields.Many2one('quanly.loai_taisan', string='Loại tài sản', tracking=True)
    image = fields.Binary(string="Hình ảnh", attachment=True)
    serial_no = fields.Char(string='Số Serial')
    manufacturer = fields.Char(string='Hãng sản xuất')
    model_year = fields.Selection([(str(num), str(num)) for num in range(2000, 2030)], string='Năm sản xuất')

    state = fields.Selection([
        ('moi', 'Mới'),               
        ('luu_tru', 'Lưu trữ'),       
        ('dang_dung', 'Đang sử dụng'),
        ('bao_tri', 'Đang bảo trì'),  
        ('thanh_ly', 'Đã thanh lý')   
    ], default='moi', string='Trạng thái', tracking=True)

    employee_id = fields.Many2one('hr.employee', string='Người sử dụng', tracking=True)
    department_id = fields.Many2one('hr.department', related='employee_id.department_id', string='Phòng ban', store=True)
    
    # [MỚI THÊM] Liên kết với model Vị trí
    location_id = fields.Many2one('quanly.diadiem', string='Vị trí lắp đặt', tracking=True)
    
    description = fields.Text(string='Mô tả chi tiết')

    vendor_id = fields.Many2one('res.partner', string='Nhà cung cấp', domain="[('supplier_rank', '>', 0)]", tracking=True)
    purchase_value = fields.Float(string='Giá mua (Nguyên giá)', required=True, tracking=True)
    purchase_date = fields.Date(string='Ngày mua', default=fields.Date.today)
    
    customer_id = fields.Many2one('res.partner', string='Người mua (Thanh lý)', domain="[('customer_rank', '>', 0)]", tracking=True)
    sale_value = fields.Float(string='Giá thanh lý', tracking=True)
    sale_date = fields.Date(string='Ngày bán')

    current_value = fields.Float(string='Giá trị còn lại', compute='_compute_current_value', store=True)
    duration_months = fields.Integer(string='Thời gian khấu hao (Tháng)', default=12)
    journal_id = fields.Many2one('account.journal', string='Sổ nhật ký', domain="[('type', '=', 'general')]")
    account_expense_id = fields.Many2one('account.account', string='TK Chi phí (642)')
    account_depreciation_id = fields.Many2one('account.account', string='TK Khấu hao (214)')
    finance_move_ids = fields.One2many('account.move', 'asset_id', string='Lịch sử Tài chính')

    repair_ids = fields.One2many('quanly.suachua', 'asset_id', string='Hồ sơ Sửa chữa')
    total_repair_cost = fields.Float(string='Tổng tiền sửa chữa', compute='_compute_repair_cost', store=True)
    repair_count = fields.Integer(string='Số lần sửa', compute='_compute_repair_count')
    
    quality_status = fields.Selection([
        ('tot', '🟢 Hoạt động tốt'),
        ('kha', '🟡 Khá (Có hao mòn)'),
        ('kem', '🔴 Kém (Cần Thanh lý)')
    ], string='Đánh giá Tình trạng', default='tot', tracking=True)
    ai_health_score = fields.Integer(string='Điểm Sức khỏe', default=100)
    ai_quality_report = fields.Text(string='AI Phân tích')
    ai_maintenance_date = fields.Date(string='Dự báo Ngày bảo trì')

    @api.model
    def create(self, vals):
        if vals.get('code', 'New') == 'New':
            vals['code'] = self.env['ir.sequence'].next_by_code('quanly.taisan') or 'New'
        return super(QuanLyTaiSan, self).create(vals)

    @api.depends('purchase_value', 'purchase_date')
    def _compute_current_value(self):
        for rec in self:
            if rec.purchase_date:
                years_used = (date.today() - rec.purchase_date).days / 365
                depreciation = rec.purchase_value * 0.1 * years_used
                rec.current_value = max(rec.purchase_value - depreciation, 0)
            else:
                rec.current_value = rec.purchase_value

    @api.depends('repair_ids.cost', 'repair_ids.state')
    def _compute_repair_cost(self):
        for rec in self:
            rec.total_repair_cost = sum(repair.cost for repair in rec.repair_ids if repair.state == 'hoan_thanh')

    @api.depends('repair_ids')
    def _compute_repair_count(self):
        for rec in self:
            rec.repair_count = len(rec.repair_ids)

    def action_create_repair_ticket(self):
        self.ensure_one()
        return {
            'name': 'Tạo Phiếu Báo hỏng',
            'type': 'ir.actions.act_window',
            'res_model': 'quanly.suachua',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_asset_id': self.id,
                'default_name': f"Sự cố: {self.name}",
            }
        }

    def action_view_repairs(self):
        self.ensure_one()
        return {
            'name': 'Lịch sử Báo hỏng & Sửa chữa',
            'type': 'ir.actions.act_window',
            'res_model': 'quanly.suachua',
            'view_mode': 'tree,form',
            'domain': [('asset_id', '=', self.id)],
            'context': {'default_asset_id': self.id},
        }

    def action_nhap_kho(self):
        for rec in self: rec.state = 'luu_tru'; rec.employee_id = False 
    def action_ban_giao(self):
        for rec in self: rec.state = 'dang_dung'
    def action_bao_tri(self):
        for rec in self: rec.state = 'bao_tri'
    def action_thanh_ly(self):
        for rec in self: rec.state = 'thanh_ly'; rec.current_value = 0 

    def action_create_purchase_bill(self):
        for rec in self:
            if not rec.vendor_id: return
            self.env['account.move'].create({
                'move_type': 'in_invoice', 'partner_id': rec.vendor_id.id, 'invoice_date': rec.purchase_date,
                'asset_id': rec.id, 'ref': f"Mua tài sản: {rec.name}",
                'invoice_line_ids': [(0, 0, {'name': rec.name, 'quantity': 1, 'price_unit': rec.purchase_value})]
            })

    def action_create_sale_invoice(self):
        for rec in self:
            if not rec.customer_id: return
            self.env['account.move'].create({
                'move_type': 'out_invoice', 'partner_id': rec.customer_id.id, 'invoice_date': rec.sale_date or fields.Date.today(),
                'asset_id': rec.id, 'ref': f"Thanh lý tài sản: {rec.name}",
                'invoice_line_ids': [(0, 0, {'name': f"Thanh lý {rec.name}", 'quantity': 1, 'price_unit': rec.sale_value})]
            })

    def action_create_depreciation_moves(self):
        for asset in self:
            if not asset.journal_id: continue
            self.env['account.move'].search([('asset_id', '=', asset.id), ('state', '=', 'draft'), ('move_type', '=', 'entry')]).unlink()
            amount = asset.purchase_value / (asset.duration_months or 1)
            start = asset.purchase_date or date.today()
            for i in range(asset.duration_months):
                self.env['account.move'].create({
                    'ref': f"Khấu hao {asset.name} - Tháng {i+1}/{asset.duration_months}",
                    'date': start + relativedelta(months=i), 'journal_id': asset.journal_id.id,
                    'asset_id': asset.id, 'move_type': 'entry',
                    'line_ids': [(0, 0, {'account_id': asset.account_expense_id.id, 'name': 'Chi phí', 'debit': amount, 'credit': 0}),
                                 (0, 0, {'account_id': asset.account_depreciation_id.id, 'name': 'Hao mòn', 'debit': 0, 'credit': amount})]
                })

    def cron_post_depreciation_entries(self):
        draft_moves = self.env['account.move'].search([('asset_id', '!=', False), ('state', '=', 'draft'), ('date', '<=', fields.Date.today()), ('move_type', '=', 'entry')])
        for move in draft_moves: move.action_post()

    def action_ai_predict_quality(self):
        for rec in self:
            score = 100
            report = f"🤖 BÁO CÁO PHÂN TÍCH TÀI SẢN: {rec.name}\n" + "-" * 40 + "\n"
            
            if rec.purchase_date:
                years_used = (date.today() - rec.purchase_date).days / 365.0
                age_penalty = int(years_used * 5)
                score -= age_penalty
                report += f"⏳ Tuổi thọ: {years_used:.1f} năm -> Đã trừ {age_penalty} điểm.\n"

            completed_repairs = rec.repair_ids.filtered(lambda r: r.state == 'hoan_thanh')
            repair_count = len(completed_repairs)
            
            if repair_count > 0:
                repair_penalty = repair_count * 10
                score -= repair_penalty
                report += f"🛠 Lịch sử hỏng: {repair_count} lần (Chi phí: {rec.total_repair_cost:,.0f}đ) -> Trừ {repair_penalty} điểm.\n"
                if rec.purchase_value > 0 and (rec.total_repair_cost / rec.purchase_value) > 0.3:
                    score -= 15
                    report += f"⚠️ CẢNH BÁO: Phí bảo trì vượt 30% giá trị gốc! (Trừ thêm 15 điểm)\n"
            else:
                report += "✅ Chưa hỏng hóc lần nào.\n"

            score = max(0, min(100, score))
            rec.ai_health_score = score
            
            if score >= 80:
                rec.quality_status = 'tot'
                rec.ai_maintenance_date = date.today() + timedelta(days=365)
                report += f"\n=> KẾT LUẬN: TỐT ({score}/100). Bảo dưỡng lại sau 1 năm."
            elif score >= 50:
                rec.quality_status = 'kha'
                rec.ai_maintenance_date = date.today() + timedelta(days=90)
                report += f"\n=> KẾT LUẬN: KHÁ ({score}/100). Đang hao mòn, kiểm tra sau 3 tháng."
            else:
                rec.quality_status = 'kem'
                rec.ai_maintenance_date = date.today()
                report += f"\n=> KẾT LUẬN: KÉM ({score}/100). Khuyến nghị THANH LÝ."
                
            rec.ai_quality_report = report