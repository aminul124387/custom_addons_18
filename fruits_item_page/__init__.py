from . import models
from . import controllers


def post_init_hook(env):
    """Make the fruits page the homepage of websites without a custom homepage."""
    env['website'].search([('homepage_url', 'in', (False, ''))]).write({'homepage_url': '/fruits'})


def uninstall_hook(env):
    env['website'].search([('homepage_url', '=', '/fruits')]).write({'homepage_url': False})
