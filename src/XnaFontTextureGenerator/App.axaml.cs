using Avalonia;
using Avalonia.Controls.ApplicationLifetimes;
using Avalonia.Markup.Xaml;
using XnaFontTextureGenerator.ViewModels;
using XnaFontTextureGenerator.Views;

namespace XnaFontTextureGenerator;

public partial class App : Application
{
    public override void Initialize()
    {
        AvaloniaXamlLoader.Load(this);
    }

    public override void OnFrameworkInitializationCompleted()
    {
        if (ApplicationLifetime is IClassicDesktopStyleApplicationLifetime application)
        {
            var window = new MainWindow();
            application.MainWindow = window;

            var mainView = window.MainView;
            mainView.DataContext = new MainViewModel(application, window.StorageProvider, mainView, mainView);
        }

        base.OnFrameworkInitializationCompleted();
    }
}
