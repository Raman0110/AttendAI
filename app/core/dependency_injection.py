"""
Dependency Injection container (like ServiceCollection in .NET).
Registers all services, repositories, and their lifetimes.
"""

from typing import Any, Callable, Dict, Type

ServiceFactory = Callable[[], Any]


class ServiceCollection:
    """DI Container (IServiceCollection equivalent)."""
    
    _services: Dict[Type[Any], Any] = {}
    
    @classmethod
    def add_singleton(cls, interface: Type[Any], implementation: Any):
        """Register singleton service."""
        cls._services[interface] = implementation
    
    @classmethod
    def add_transient(cls, interface: Type[Any], factory: ServiceFactory):
        """Register transient service (new instance each time)."""
        cls._services[interface] = factory
    
    @classmethod
    def resolve(cls, interface: Type[Any]):
        """Resolve a service."""
        if interface not in cls._services:
            raise KeyError(f"Service not registered: {interface.__name__}")
        
        service = cls._services[interface]
        if callable(service):
            return service()
        return service


# Global container
services = ServiceCollection()
