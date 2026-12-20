import pytest

from api.ingest.nhl_client import NhlClient


def Test_GamePageParams_TestGameLines_ExpectGameBreakdown() -> None:
   cayenne = 'franchiseId=5 and gameTypeId=2 and seasonId<=20242025 and seasonId>=20242025'

   params = NhlClient._game_page_params( cayenne )

   assert params[ 'isGame' ] == 'true'
   assert params[ 'sort' ] == NhlClient.PLAYER_SORT
   assert params[ 'cayenneExp' ] == cayenne


def Test_PageParams_TestSeasonTotals_ExpectPlayerSort() -> None:
   params = NhlClient._page_params( 'gameTypeId=2 and seasonId<=20242025 and seasonId>=20242025' )

   assert params[ 'isGame' ] == 'false'
   assert params[ 'sort' ] == NhlClient.PLAYER_SORT


def Test_SeasonExp_TestSeason_ExpectClosedRange() -> None:
   assert NhlClient._season_exp( 20242025 ) == (
      'gameTypeId=2 and seasonId<=20242025 and seasonId>=20242025' )


def Test_GameExp_TestFranchise_ExpectFranchiseBeforeSeason() -> None:
   assert NhlClient._game_exp( 20242025, 5 ) == (
      'franchiseId=5 and gameTypeId=2 and seasonId<=20242025 and seasonId>=20242025' )


def Test_FranchiseId_TestAbbrev_ExpectFranchise(
      monkeypatch: pytest.MonkeyPatch ) -> None:
   monkeypatch.setattr(
      NhlClient,
      '_team_rows',
      classmethod( lambda cls: [
         { 'triCode': 'TOR', 'franchiseId': 5 },
         { 'triCode': 'BOS', 'franchiseId': 6 },
      ] ) )

   assert NhlClient._franchise_id( 'TOR' ) == 5
