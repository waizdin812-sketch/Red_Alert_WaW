# -*- coding: utf-8 -*-
"""统一日志管理器

提供详细和简略两种日志模式：
- simple: 只记录关键操作和错误
- detailed: 记录所有函数调用和详细信息
"""
import logging

# 全局日志级别控制
_LOGGING_LEVEL = 'simple'  # 'simple' 或 'detailed'


def set_logging_level(level):
    """设置全局日志详细程度
    
    参数:
        level: 'simple' 或 'detailed'
    """
    global _LOGGING_LEVEL
    if level in ['simple', 'detailed']:
        _LOGGING_LEVEL = level
        logging.info(f'日志详细程度已设置为: {level}')
    else:
        logging.warning(f'无效的日志级别: {level}，保持当前设置: {_LOGGING_LEVEL}')


def get_logging_level():
    """获取当前日志详细程度"""
    return _LOGGING_LEVEL


def log_function_call(func):
    """装饰器：自动记录函数调用（仅在 detailed 模式下）
    
    使用方式:
        @log_function_call
        def my_function(arg1, arg2):
            pass
    """
    import functools
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        if _LOGGING_LEVEL == 'detailed':
            # 获取文件名和函数名
            import inspect
            module = inspect.getmodule(func)
            file_name = module.__file__ if module else 'unknown'
            func_name = func.__name__
            
            # 记录函数调用
            logging.info(f'[{file_name}] 调用函数: {func_name}()')
        
        return func(*args, **kwargs)
    
    return wrapper


def log_method_call(method):
    """装饰器：自动记录类方法调用（仅在 detailed 模式下）
    
    使用方式:
        class MyClass:
            @log_method_call
            def my_method(self, arg1):
                pass
    """
    import functools
    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        if _LOGGING_LEVEL == 'detailed':
            # 获取类名和方法名
            class_name = self.__class__.__name__
            method_name = method.__name__
            module = inspect.getmodule(method)
            file_name = module.__file__ if module else 'unknown'
            
            # 记录方法调用
            logging.info(f'[{file_name}] {class_name}.{method_name}() 被调用')
        
        return method(self, *args, **kwargs)
    
    return wrapper


def log_info(message, file_name=None, func_name=None, force=False):
    """记录信息日志
    
    参数:
        message: 日志消息
        file_name: 文件名（可选）
        func_name: 函数名（可选）
        force: 是否强制记录（即使在 simple 模式下）
    """
    # DPI/high-DPI diagnostics are intentionally silent in production logs.
    # Keep the scaling behavior unchanged; only suppress verbose telemetry.
    lowered_message = str(message).lower()
    if 'highdpi' in lowered_message:
        return
    if force or _LOGGING_LEVEL == 'detailed':
        if file_name and func_name:
            logging.info(f'[{file_name}] {func_name}: {message}')
        elif func_name:
            logging.info(f'{func_name}: {message}')
        else:
            logging.info(message)


def log_error(message, file_name=None, func_name=None):
    """记录错误日志（始终记录，不受日志级别影响）
    
    参数:
        message: 日志消息
        file_name: 文件名（可选）
        func_name: 函数名（可选）
    """
    if file_name and func_name:
        logging.error(f'[{file_name}] {func_name}: {message}')
    elif func_name:
        logging.error(f'{func_name}: {message}')
    else:
        logging.error(message)


def log_warning(message, file_name=None, func_name=None):
    """记录警告日志（始终记录，不受日志级别影响）
    
    参数:
        message: 日志消息
        file_name: 文件名（可选）
        func_name: 函数名（可选）
    """
    if file_name and func_name:
        logging.warning(f'[{file_name}] {func_name}: {message}')
    elif func_name:
        logging.warning(f'{func_name}: {message}')
    else:
        logging.warning(message)
