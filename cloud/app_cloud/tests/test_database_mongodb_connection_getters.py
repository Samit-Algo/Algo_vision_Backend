def test_get_specific_collections(monkeypatch):
    from cloud.app_cloud.database import mongodb_connection as dbmod

    class FakeDB:
        def __getitem__(self, name: str):
            return f"COL::{name}"

    monkeypatch.setattr(dbmod, "get_database", lambda: FakeDB())

    assert dbmod.get_user_collection() == "COL::users"
    assert dbmod.get_organization_collection() == "COL::organizations"
    assert dbmod.get_event_collection() == "COL::events"



