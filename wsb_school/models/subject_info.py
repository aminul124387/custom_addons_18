# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from datetime import date


class SubjectInfo(models.Model):
    _name = 'subject.info'
    _description = 'WSB Personalized Learning Plan'

    subject_id = fields.Char(string='Subject ID')
    subject = fields.Char(string='Subject')