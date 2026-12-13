"""Phone scans reuse the async email batch runner with kind="phone"."""

import asyncio
import concurrent.futures
from pathlib import Path
from types import ModuleType
from typing import List, Union

from doxxx.cli.theme import print_category_header
from doxxx.core import email_orchestrator
from doxxx.core.helpers import ScanConfig, load_modules, load_phone_categories
from doxxx.core.result import Result


async def _run_phone_module_batch_async(
    module: Union[ModuleType, List[ModuleType]], phone: str, configs: ScanConfig
) -> List[Result]:
    loop = asyncio.get_running_loop()
    loop.set_default_executor(concurrent.futures.ThreadPoolExecutor(max_workers=250))
    modules = [module] if isinstance(module, ModuleType) else list(module)
    return await email_orchestrator._run_batch(
        modules, phone, configs, printed_cats=set(), kind="phone"
    )


def run_phone_module_batch(
    module: Union[ModuleType, List[ModuleType]], phone: str, configs: ScanConfig
) -> List[Result]:
    return asyncio.run(_run_phone_module_batch_async(module, phone, configs))


async def _run_phone_category_batch_async(
    category_path: Path, phone: str, configs: ScanConfig
) -> List[Result]:
    loop = asyncio.get_running_loop()
    loop.set_default_executor(concurrent.futures.ThreadPoolExecutor(max_workers=250))
    cat_name = category_path.stem.capitalize()
    printed_cats = set()
    if configs.show_all:
        print_category_header(cat_name)
        printed_cats.add(cat_name)
    return await email_orchestrator._run_batch(
        load_modules(category_path),
        phone,
        configs,
        printed_cats=printed_cats,
        cat_override=cat_name,
        kind="phone",
    )


def run_phone_category_batch(category_path: Path, phone: str, configs: ScanConfig) -> List[Result]:
    return asyncio.run(_run_phone_category_batch_async(category_path, phone, configs))


async def _run_phone_full_batch_async(phone: str, configs: ScanConfig) -> List[Result]:
    loop = asyncio.get_running_loop()
    loop.set_default_executor(concurrent.futures.ThreadPoolExecutor(max_workers=250))
    modules = [
        module
        for cat_path in load_phone_categories(configs.no_nsfw).values()
        for module in load_modules(cat_path)
    ]
    return await email_orchestrator._run_batch(
        modules, phone, configs, printed_cats=set(), kind="phone"
    )


def run_phone_full_batch(phone: str, configs: ScanConfig) -> List[Result]:
    return asyncio.run(_run_phone_full_batch_async(phone, configs))
