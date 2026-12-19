using Microsoft.AspNetCore.Mvc;
using Nop.Plugin.Widgets.ProProductDocuments.Factories;
using Nop.Web.Framework.Components;
using Nop.Web.Models.Catalog;

namespace Nop.Plugin.Widgets.ProProductDocuments.Components;

/// <summary>
/// Represents the view component to display product documents on the product details page
/// </summary>
public partial class ProductDocumentsViewComponent : NopViewComponent
{
    #region Fields

    protected readonly IProductDocumentModelFactory _productDocumentModelFactory;

    #endregion

    #region Ctor

    public ProductDocumentsViewComponent(IProductDocumentModelFactory productDocumentModelFactory)
    {
        _productDocumentModelFactory = productDocumentModelFactory;
    }

    #endregion

    #region Methods

    /// <summary>
    /// Invoke view component
    /// </summary>
    /// <param name="widgetZone">Widget zone name</param>
    /// <param name="additionalData">Additional data</param>
    /// <returns>
    /// A task that represents the asynchronous operation
    /// The task result contains the view component result
    /// </returns>
    public async Task<IViewComponentResult> InvokeAsync(string widgetZone, object additionalData)
    {
        var productId = GetProductId(additionalData);
        if (productId == 0)
            return Content(string.Empty);

        var model = await _productDocumentModelFactory.PreparePublicProductDocumentsModelAsync(productId);
        if (!model.Documents.Any())
            return Content(string.Empty);

        return View("~/Plugins/Widgets.ProProductDocuments/Views/ProductDocuments.cshtml", model);
    }

    #endregion

    #region Utilities

    /// <summary>
    /// Get a product identifier from the widget zone data
    /// </summary>
    /// <param name="additionalData">Additional data passed to the widget zone</param>
    /// <returns>Product identifier</returns>
    protected virtual int GetProductId(object additionalData)
    {
        if (additionalData is ProductDetailsModel productModel)
            return productModel.Id;

        //quick tabs attachments tab: the product identifier is put into RouteData by ProductTabController
        if (RouteData.Values.TryGetValue("productid", out var productIdValue)
            && int.TryParse(productIdValue?.ToString(), out var productId))
            return productId;

        return 0;
    }

    #endregion
}
