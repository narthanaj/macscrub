"""Module registry for MacScrub cleanup modules."""

from .timemachine import TimeMachineModule
from .caches import CachesModule
from .logs import LogsModule
from .devops import DevOpsModule
from .trash import TrashModule


def get_all_modules():
    """Return instances of all available cleanup modules."""
    return [
        TimeMachineModule(),
        CachesModule(),
        LogsModule(),
        DevOpsModule(),
        TrashModule(),
    ]


def get_module_by_name(name: str):
    """Get a specific module by name."""
    modules = {
        'timemachine': TimeMachineModule,
        'caches': CachesModule,
        'logs': LogsModule,
        'devops': DevOpsModule,
        'trash': TrashModule,
    }
    module_class = modules.get(name.lower())
    if module_class:
        return module_class()
    return None


def get_available_module_names():
    """Return list of available module names."""
    return ['timemachine', 'caches', 'logs', 'devops', 'trash']
