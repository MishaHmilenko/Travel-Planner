class ProjectNotFoundError(Exception):
    pass


class PlaceNotFoundError(Exception):
    pass


class ProjectHasVisitedPlacesError(Exception):
    pass


class ExternalPlaceNotFoundError(Exception):
    pass


class ProjectPlaceLimitExceededError(Exception):
    pass


class PlaceAlreadyInProjectError(Exception):
    pass
