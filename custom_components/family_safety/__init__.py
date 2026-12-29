"""Microsoft Family Safety integration."""

import logging

from pyfamilysafety import FamilySafety
from pyfamilysafety.authenticator import Authenticator
from pyfamilysafety.exceptions import HttpException, Unauthorized, AggregatorException

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import (
    ConfigEntryAuthFailed,
    HomeAssistantError
)

from .const import AGG_ERROR, CONF_EXPR_DEFAULT, CONF_KEY_EXPR
from .coordinator import FamilySafetyCoordinator
from .config_entry import FamilySafetyConfigEntry

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR, Platform.SWITCH]


async def async_setup_entry(hass: HomeAssistant, entry: FamilySafetyConfigEntry) -> bool:
    """Create ConfigEntry."""
    _LOGGER.debug("Got request to setup entry.")
    try:
        auth = await Authenticator.create(
            token=entry.options.get(
                "refresh_token", entry.options.get("refresh_token", entry.data.get("refresh_token"))),
            use_refresh_token=True
        )
        familysafety = FamilySafety(auth)
        familysafety.experimental = entry.options.get(CONF_KEY_EXPR, CONF_EXPR_DEFAULT)
        await familysafety.update()
        _LOGGER.debug("Login successful, setting up coordinator.")
        entry.runtime_data = FamilySafetyCoordinator(
            hass,
            familysafety,
            entry.options.get("update_interval", entry.data["update_interval"]))
    except AggregatorException as err:
        _LOGGER.error(AGG_ERROR)
        raise CannotConnect from err
    except Unauthorized as err:
        raise ConfigEntryAuthFailed from err
    except HttpException as err:
        _LOGGER.error(err)
        raise CannotConnect from err
    except Exception as err:
        _LOGGER.error(err)
        raise CannotConnect from err

    async def update_listener(hass: HomeAssistant, entry: ConfigEntry):
        """Update listener."""
        await hass.config_entries.async_reload(entry.entry_id)

    entry.async_on_unload(entry.add_update_listener(update_listener))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: FamilySafetyConfigEntry) -> bool:
    """Unload a config entry."""
    _LOGGER.debug("Unloading config entry %s", entry.entry_id)
    await entry.runtime_data.api.close()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


class CannotConnect(HomeAssistantError):
    """Error to indicate we cannot connect."""
