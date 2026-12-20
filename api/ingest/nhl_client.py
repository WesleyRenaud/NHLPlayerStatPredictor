from __future__ import annotations

from .json_file_cache import JsonFileCache
from .json_http_client import JsonHttpClient
from ..season_length import SeasonLength
from ..skaters.skater_bio import SkaterBio
from ..skaters.skater_summary import SkaterSummary
from ..types import Types


class NhlClient():
   STATS_BASE = 'https://api.nhle.com/stats/rest/en'
   WEB_BASE = 'https://api-web.nhle.com'
   PAGE_SIZE = 100
   REGULAR_SEASON_GAME_TYPE_ID = 2
   PLAYER_SORT = '[{"property":"playerId","direction":"ASC"}]'

   @classmethod
   def seasons( cls, force: bool = False ) -> list[ SeasonLength ]:
      return SeasonLength.from_rows(
         JsonFileCache().get_list( 'seasons', cls._fetch_seasons, force ) )


   @classmethod
   def skater_summary( cls, season_id: int, force: bool = False ) -> list[ SkaterSummary ]:
      return SkaterSummary.from_rows( cls._skater_report( 'summary', season_id, force ) )


   @classmethod
   def skater_bios( cls, season_id: int, force: bool = False ) -> list[ SkaterBio ]:
      return SkaterBio.from_rows( cls._skater_report( 'bios', season_id, force ) )


   @classmethod
   def player_landing( cls, player_id: int, force: bool = False ) -> Types.JsonObject:
      return JsonFileCache().get_object(
         f'player_landing_{ player_id }',
         lambda: cls._fetch_player_landing( player_id ),
         force )


   @classmethod
   def standings( cls, force: bool = False ) -> Types.JsonObject:
      return JsonFileCache().get_object(
         'standings',
         cls._fetch_standings,
         force )


   @classmethod
   def roster( cls, team_abbrev: str, force: bool = False ) -> Types.JsonObject:
      return JsonFileCache().get_object(
         f'roster_{ team_abbrev }_current',
         lambda: cls._fetch_roster( team_abbrev ),
         force )


   @classmethod
   def season_roster(
         cls,
         team_abbrev: str,
         season_id: int,
         force: bool = False ) -> Types.JsonObject:
      return JsonFileCache().get_object(
         f'roster_{ team_abbrev }_{ season_id }',
         lambda: cls._fetch_season_roster( team_abbrev, season_id ),
         force )


   @classmethod
   def skater_timeonice(
         cls,
         season_id: int,
         force: bool = False ) -> Types.JsonObjectList:
      return cls._skater_report( 'timeonice', season_id, force )


   @classmethod
   def skater_games(
         cls,
         season_id: int,
         team_abbrev: str,
         force: bool = False ) -> Types.JsonObjectList:
      return JsonFileCache().get_list(
         f'skater_games_{ season_id }_{ team_abbrev }',
         lambda: cls._fetch_skater_games( season_id, team_abbrev ),
         force )


   @classmethod
   def _skater_report(
         cls,
         report: str,
         season_id: int,
         force: bool ) -> Types.JsonObjectList:
      return JsonFileCache().get_list(
         f'skater_{ report }_{ season_id }',
         lambda: cls._fetch_skater_report( report, season_id ),
         force )


   @classmethod
   def _fetch_skater_report(
         cls,
         report: str,
         season_id: int ) -> Types.JsonObjectList:
      return cls._fetch_all_rows(
         f'{ NhlClient.STATS_BASE }/skater/{ report }',
         cls._page_params( cls._season_exp( season_id ) ) )


   @classmethod
   def _fetch_seasons( cls ) -> Types.JsonObjectList:
      return cls._data_rows(
         JsonHttpClient.get_json( f'{ NhlClient.STATS_BASE }/season' ) )


   @classmethod
   def _fetch_player_landing( cls, player_id: int ) -> Types.JsonObject:
      payload = JsonHttpClient.get_json(
         f'{ NhlClient.WEB_BASE }/v1/player/{ player_id }/landing' )

      if isinstance( payload, dict ):
         return payload

      return {}


   @classmethod
   def _fetch_standings( cls ) -> Types.JsonObject:
      payload = JsonHttpClient.get_json( f'{ NhlClient.WEB_BASE }/v1/standings/now' )

      if isinstance( payload, dict ):
         return payload

      return {}


   @classmethod
   def _fetch_roster( cls, team_abbrev: str ) -> Types.JsonObject:
      return cls._roster_payload( f'{ team_abbrev }/current' )


   @classmethod
   def _fetch_season_roster( cls, team_abbrev: str, season_id: int ) -> Types.JsonObject:
      return cls._roster_payload( f'{ team_abbrev }/{ season_id }' )


   @classmethod
   def _roster_payload( cls, path: str ) -> Types.JsonObject:
      payload = JsonHttpClient.get_json( f'{ NhlClient.WEB_BASE }/v1/roster/{ path }' )

      if isinstance( payload, dict ):
         return payload

      return {}


   @classmethod
   def _fetch_skater_games(
         cls,
         season_id: int,
         team_abbrev: str ) -> Types.JsonObjectList:
      return cls._fetch_all_rows(
         f'{ NhlClient.STATS_BASE }/skater/summary',
         cls._game_page_params(
            cls._game_exp( season_id, cls._franchise_id( team_abbrev ) ) ) )


   @classmethod
   def _fetch_all_rows(
         cls,
         report_url: str,
         params: dict[ str, str | int ] ) -> Types.JsonObjectList:
      rows: Types.JsonObjectList = []
      start = 0
      total: int | None = None

      while total is None or start < total:
         payload = JsonHttpClient.get_json(
            report_url,
            params={ **params, 'start': start, 'limit': NhlClient.PAGE_SIZE } )
         batch = cls._data_rows( payload )
         total = cls._total( payload )

         if not batch:
            break

         rows.extend( batch )
         start += NhlClient.PAGE_SIZE

      return rows


   @classmethod
   def _season_exp( cls, season_id: int ) -> str:
      return (
         f'gameTypeId={ NhlClient.REGULAR_SEASON_GAME_TYPE_ID } '
         f'and seasonId<={ season_id } '
         f'and seasonId>={ season_id }' )


   @classmethod
   def _game_exp( cls, season_id: int, franchise_id: int ) -> str:
      return f'franchiseId={ franchise_id } and { cls._season_exp( season_id ) }'


   @classmethod
   def _franchise_id( cls, team_abbrev: str ) -> int:
      for row in cls._team_rows():
         if str( row.get( 'triCode' ) ) == team_abbrev:
            return int( row[ 'franchiseId' ] )

      raise RuntimeError( f'No NHL franchise for { team_abbrev }' )


   @classmethod
   def _team_rows( cls ) -> Types.JsonObjectList:
      return JsonFileCache().get_list( 'teams', cls._fetch_teams, False )


   @classmethod
   def _fetch_teams( cls ) -> Types.JsonObjectList:
      return cls._data_rows(
         JsonHttpClient.get_json( f'{ NhlClient.STATS_BASE }/team' ) )


   @classmethod
   def _page_params( cls, cayenne_exp: str ) -> dict[ str, str | int ]:
      return {
         'isAggregate': 'false',
         'isGame': 'false',
         'sort': NhlClient.PLAYER_SORT,
         'cayenneExp': cayenne_exp,
      }


   @classmethod
   def _game_page_params( cls, cayenne_exp: str ) -> dict[ str, str | int ]:
      return {
         'isAggregate': 'false',
         'isGame': 'true',
         'sort': NhlClient.PLAYER_SORT,
         'cayenneExp': cayenne_exp,
      }


   @classmethod
   def _data_rows(
         cls,
         payload: Types.JsonObject | Types.JsonObjectList ) -> Types.JsonObjectList:
      if not isinstance( payload, dict ):
         return []

      raw_rows = payload.get( 'data' ) or []

      if not isinstance( raw_rows, list ):
         return []

      return [ row for row in raw_rows if isinstance( row, dict ) ]


   @classmethod
   def _total(
         cls,
         payload: Types.JsonObject | Types.JsonObjectList ) -> int:
      if not isinstance( payload, dict ):
         return 0

      return int( payload.get( 'total' ) or 0 )
