from abc import ABC, abstractmethod

class UseCaseInterface(ABC):
    """Use Case Interface"""

    @abstractmethod
    def run(self) -> None:
        """Use case execution method.
        
            Raises:
                NotImplementedError: If the method is not implemented."""
        raise NotImplementedError("This method should be overridden by subclasses.")