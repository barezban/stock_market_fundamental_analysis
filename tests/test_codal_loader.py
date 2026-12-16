from src.loaders.codal.codal_loader import CodalLoader

def test_codal_loader_uses_shared_stats():

    loader = CodalLoader()

    assert loader.api_client.stats is loader.stats
    assert loader.downloader.stats is loader.stats
    assert loader.processor.api_client.stats is loader.stats

    loader.close()