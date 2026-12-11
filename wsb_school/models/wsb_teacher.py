# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class WsbTeacher(models.Model):
    _name = 'wsb.teacher'
    _description = 'WSB Teacher / Staff'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'
    _order = 'category, name'

    name = fields.Char('Name', required=True, tracking=True)
    teacher_id = fields.Char('Staff ID', readonly=True, copy=False,
                               default=lambda self: _('New'))
    photo = fields.Binary('Photo', attachment=True)
    category = fields.Selection([
        ('hrt', 'HRT (Home Room Teacher)'),
        ('assistant_hrt', 'Assistant HRT'),
        ('subject_teacher', 'Subject Teacher'),
        ('coordinator', 'Coordinator'),
        ('admin', 'Admin Staff'),
        ('principal', 'Principal'),
    ], 'Category', required=True, default='hrt', tracking=True)
    subject_ids = fields.Many2many('wsb.subject', string='Subjects')
    grade_ids = fields.Many2many('wsb.grade.config',
                                  string='Assigned Grades')
    mobile = fields.Char('Mobile')
    email = fields.Char('Email')
    join_date = fields.Date('Joining Date', default=fields.Date.today)
    active = fields.Boolean('Active', default=True)
    state = fields.Selection([
        ('active', 'Active'),
        ('on_leave', 'On Leave'),
        ('resigned', 'Resigned'),
    ], 'Status', default='active', tracking=True)
    notes = fields.Text('Notes')

    # ── Computed ──────────────────────────────────────────────────────────────
    student_ids = fields.One2many('wsb.student', 'hrt_id', 'Students (HRT)')
    student_count = fields.Integer('# Students', compute='_compute_student_count')
    observation_ids = fields.One2many('wsb.classroom.observation',
                                       'teacher_observed_id', 'Observations')
    observation_count = fields.Integer('# Observations',
                                        compute='_compute_obs_count')

    @api.depends('student_ids')
    def _compute_student_count(self):
        for r in self:
            r.student_count = len(r.student_ids)

    @api.depends('observation_ids')
    def _compute_obs_count(self):
        for r in self:
            r.observation_count = len(r.observation_ids)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('teacher_id', _('New')) == _('New'):
                vals['teacher_id'] = self.env['ir.sequence'].next_by_code(
                    'wsb.teacher') or _('New')
        return super().create(vals_list)


class WsbSubject(models.Model):
    _name = 'wsb.subject'
    _description = 'WSB Subject'
    _order = 'name'

    name = fields.Char('Subject', required=True)
    code = fields.Char('Code')
    active = fields.Boolean(default=True)


class WsbGradeConfig(models.Model):
    _name = 'wsb.grade.config'
    _description = 'WSB Grade Configuration'
    _order = 'sequence'

    name = fields.Char('Grade Label', required=True)
    code = fields.Char('Code')
    sequence = fields.Integer('Sequence', default=10)
    active = fields.Boolean(default=True)
