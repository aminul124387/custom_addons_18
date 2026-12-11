# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class WsbStudent(models.Model):
    _name = 'wsb.student'
    _description = 'WSB Student'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'
    _order = 'grade, name'

    # ── Identity ──────────────────────────────────────────────────────────────
    name = fields.Char('Student Name', required=True, tracking=True)
    student_id = fields.Char('Student ID', readonly=True, copy=False,
                              default=lambda self: _('New'))
    photo = fields.Binary('Photo', attachment=True)
    date_of_birth = fields.Date('Date of Birth')
    gender = fields.Selection([('male', 'Male'), ('female', 'Female'),
                                ('other', 'Other')], 'Gender')
    blood_group = fields.Selection([
        ('A+', 'A+'), ('A-', 'A-'), ('B+', 'B+'), ('B-', 'B-'),
        ('AB+', 'AB+'), ('AB-', 'AB-'), ('O+', 'O+'), ('O-', 'O-'),
    ], 'Blood Group')
    nationality = fields.Char('Nationality', default='Bangladeshi')
    religion = fields.Char('Religion')

    # ── Academic ──────────────────────────────────────────────────────────────
    grade = fields.Selection([
        ('nursery', 'Nursery'), ('kg', 'KG'),
        ('1', 'Grade 1'), ('2', 'Grade 2'), ('3', 'Grade 3'),
        ('4', 'Grade 4'), ('5', 'Grade 5'), ('6', 'Grade 6'),
        ('7', 'Grade 7'), ('8', 'Grade 8'), ('9', 'Grade 9'),
        ('10', 'Grade 10'),
    ], 'Grade', required=True, tracking=True)
    section = fields.Char('Section')
    roll_no = fields.Char('Roll No')
    admission_date = fields.Date('Admission Date', default=fields.Date.today)
    academic_year = fields.Char('Academic Year',
                                 default=lambda self: str(fields.Date.today().year))
    medium = fields.Char('Medium', default='English', readonly=True)
    school_name = fields.Char('School', default='WSB', readonly=True)

    # ── HRT / Staff Links ─────────────────────────────────────────────────────
    hrt_id = fields.Many2one('wsb.teacher', 'HRT (Home Room Teacher)',
                              tracking=True)
    assistant_hrt_ids = fields.Many2many('wsb.teacher',
                                          'wsb_student_asst_hrt_rel',
                                          'student_id', 'teacher_id',
                                          'Assistant HRTs')

    # ── Parents / Guardian ────────────────────────────────────────────────────
    father_name = fields.Char("Father's Name")
    mother_name = fields.Char("Mother's Name")
    guardian_name = fields.Char('Guardian Name')
    guardian_relation = fields.Char('Relation')
    contact_mobile = fields.Char('Mobile')
    contact_email = fields.Char('Email')
    address = fields.Text('Address')

    # ── Status ────────────────────────────────────────────────────────────────
    state = fields.Selection([
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('graduated', 'Graduated'),
        ('transferred', 'Transferred'),
    ], 'Status', default='active', tracking=True)
    active = fields.Boolean('Active', default=True)

    # ── Computed Stats (from learning plans) ─────────────────────────────────
    learning_plan_ids = fields.One2many('wsb.learning.plan', 'student_id',
                                         'Learning Plans')
    learning_plan_count = fields.Integer('Plans',
                                          compute='_compute_plan_count')
    total_points_ytd = fields.Integer('Points YTD',
                                       compute='_compute_points', store=True)
    total_points_month = fields.Integer('Points This Month',
                                         compute='_compute_points', store=True)

    # ── Notes ─────────────────────────────────────────────────────────────────
    notes = fields.Html('General Notes')

    # ── Sequence ──────────────────────────────────────────────────────────────
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('student_id', _('New')) == _('New'):
                vals['student_id'] = self.env['ir.sequence'].next_by_code(
                    'wsb.student') or _('New')
        return super().create(vals_list)

    @api.depends('learning_plan_ids')
    def _compute_plan_count(self):
        for rec in self:
            rec.learning_plan_count = len(rec.learning_plan_ids)

    @api.depends('learning_plan_ids.points_month',
                 'learning_plan_ids.points_ytd')
    def _compute_points(self):
        for rec in self:
            rec.total_points_month = sum(
                rec.learning_plan_ids.mapped('points_month'))
            rec.total_points_ytd = sum(
                rec.learning_plan_ids.mapped('points_ytd'))

    def action_view_learning_plans(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Learning Plans — %s' % self.name,
            'res_model': 'wsb.learning.plan',
            'view_mode': 'list,form',
            'domain': [('student_id', '=', self.id)],
            'context': {'default_student_id': self.id},
        }
